"""LLM access through the OpenAI-compatible API that both Groq and Gemini offer (free tiers).

Resilience is AI-only: primary model -> backup model -> the other provider. If every model fails
(rate limit, outage, retired model), the orchestrator hands the step to a human coordinator."""
import asyncio
import logging
import re

from openai import AsyncOpenAI

from ..core.config import settings

log = logging.getLogger("pepilot.llm")


class LLMUnavailable(Exception):
    pass


_clients: dict[str, AsyncOpenAI] = {}
last_good: str | None = None  # "provider/model" that answered most recently (shown on the dashboard)
rejected_tool_calls: list[str] = []  # tool calls a provider refused because the tool was not offered (state-gated)


def _client(attempt: dict) -> AsyncOpenAI:
    if attempt["provider"] not in _clients:
        # no SDK retries: on failure we move straight to the next model in the chain
        _clients[attempt["provider"]] = AsyncOpenAI(api_key=attempt["key"], base_url=attempt["base_url"],
                                                    timeout=60, max_retries=0)
    return _clients[attempt["provider"]]


def _strict_schema(tools: list) -> list:
    """Gemini's OpenAI-compatible endpoint rejects nullable type lists; send plain types there."""
    def fix(node):
        if isinstance(node, dict):
            out = {k: fix(v) for k, v in node.items()}
            if isinstance(out.get("type"), list):
                out["type"] = next((t for t in out["type"] if t != "null"), "string")
            if isinstance(out.get("enum"), list):
                out["enum"] = [v for v in out["enum"] if v is not None]
            return out
        if isinstance(node, list):
            return [fix(x) for x in node]
        return node
    return fix(tools)


def _retry_after(err: Exception) -> float | None:
    """Seconds to wait if this was a free-tier rate limit ('Please try again in 4.08s')."""
    text = str(err)
    if "429" not in text and "rate limit" not in text.lower():
        return None
    m = re.search(r"try again in ([0-9.]+)\s*(ms|s)", text)
    if not m:
        return 6.0
    secs = float(m.group(1)) / (1000 if m.group(2) == "ms" else 1)
    return min(max(secs, 1.0), 20.0)


async def _call(attempt: dict, messages: list, tools: list):
    extra = {}
    if attempt["provider"] == "gemini" or "gpt-oss" in attempt["model"]:
        extra["reasoning_effort"] = "low"  # thinking models: keep the agent fast
    if tools:  # with no tools, send neither field: Groq rejects "tool_choice": null with a 400 on every model
        extra["tools"] = _strict_schema(tools) if attempt["provider"] == "gemini" else tools
        extra["tool_choice"] = "auto"
    return await _client(attempt).chat.completions.create(
        model=attempt["model"], messages=messages, temperature=0.1,
        # Groq counts max_tokens against the free per-minute token budget, so keep it tight there
        max_tokens=4096 if attempt["provider"] == "gemini" else 1024, **extra)


async def chat(messages: list, tools: list, chain: list | None = None):
    """Returns (message, "provider/model"). Tries every model; if all are only rate-limited, waits the time the
    provider asks for and tries again (twice). Raises LLMUnavailable if every model still fails.
    `chain` overrides the configured model order (used by the safety classifier and the experiments)."""
    global last_good
    chain = chain if chain is not None else (settings.llm_chain if settings.LLM_ENABLED else [])
    if not chain:
        raise LLMUnavailable("no LLM API key configured (GROQ_API_KEY or GEMINI_API_KEY)")
    # try the model that worked last time first, to avoid re-hitting a rate-limited one
    chain = sorted(chain, key=lambda a: f"{a['provider']}/{a['model']}" != last_good)
    errors: list[str] = []
    for round_no in range(3):
        waits = []
        for attempt in chain:
            name = f"{attempt['provider']}/{attempt['model']}"
            try:
                try:
                    resp = await _call(attempt, messages, tools)
                except Exception as e:
                    if "tool call validation failed" not in str(e).lower():
                        raise
                    # the model asked for a tool that is not offered in this case state; the provider refused it.
                    # Tell the model once and retry, instead of handing the whole step to a human.
                    rejected = rejected_tool_calls.append(name) or name
                    log.warning("LLM %s called a tool that is not available in this state; retrying once", rejected)
                    note = {"role": "user", "content": "SYSTEM CHECK: you called a tool that is not available in the "
                            "current case state. Use only the tools you are given now."}
                    resp = await _call(attempt, [*messages, note], tools)
                last_good = name
                return resp.choices[0].message, name
            except Exception as e:  # rate limit, bad model name, network...
                log.warning("LLM %s failed: %s", name, str(e)[:400].replace("\n", " "))
                errors.append(f"{name}: {type(e).__name__}: {str(e)[:160]}")
                wait = _retry_after(e)
                if wait:
                    waits.append(wait)
        if not waits or round_no == 2:
            break
        await asyncio.sleep(min(waits))  # every model was busy: wait as long as the provider asked, then retry
    raise LLMUnavailable(" | ".join(errors[-4:]))
