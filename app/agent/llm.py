"""LLM access through the OpenAI-compatible API that both Groq and Gemini offer (free tiers).

Resilience is AI-only: primary model -> backup model -> the other provider. If every model fails
(rate limit, outage, retired model), the orchestrator hands the step to a human coordinator."""
import logging

from openai import AsyncOpenAI

from ..core.config import settings

log = logging.getLogger("pepilot.llm")


class LLMUnavailable(Exception):
    pass


_clients: dict[str, AsyncOpenAI] = {}
last_good: str | None = None  # "provider/model" that answered most recently (shown on the dashboard)


def _client(attempt: dict) -> AsyncOpenAI:
    if attempt["provider"] not in _clients:
        # no SDK retries: on failure we move straight to the next model in the chain
        _clients[attempt["provider"]] = AsyncOpenAI(api_key=attempt["key"], base_url=attempt["base_url"],
                                                    timeout=60, max_retries=0)
    return _clients[attempt["provider"]]


async def chat(messages: list, tools: list):
    """Returns (message, "provider/model"). Raises LLMUnavailable if every configured model fails."""
    global last_good
    chain = settings.llm_chain if settings.LLM_ENABLED else []
    if not chain:
        raise LLMUnavailable("no LLM API key configured (GROQ_API_KEY or GEMINI_API_KEY)")
    # try the model that worked last time first, to avoid re-hitting a rate-limited one
    chain = sorted(chain, key=lambda a: f"{a['provider']}/{a['model']}" != last_good)
    errors = []
    for attempt in chain:
        name = f"{attempt['provider']}/{attempt['model']}"
        try:
            extra = {}
            if attempt["provider"] == "gemini" or "gpt-oss" in attempt["model"]:
                extra["reasoning_effort"] = "low"  # thinking models: keep the agent fast
            resp = await _client(attempt).chat.completions.create(
                model=attempt["model"], messages=messages, tools=tools or None,
                tool_choice="auto" if tools else None, temperature=0.1,
                # Groq counts max_tokens against the free per-minute token budget, so keep it tight there
                max_tokens=4096 if attempt["provider"] == "gemini" else 1024, **extra)
            last_good = name
            return resp.choices[0].message, name
        except Exception as e:  # rate limit, bad model name, network...
            log.warning("LLM %s failed: %s", name, e)
            errors.append(f"{name}: {type(e).__name__}: {str(e)[:160]}")
    raise LLMUnavailable(" | ".join(errors))
