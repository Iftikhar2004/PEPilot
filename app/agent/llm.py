"""LLM access through the OpenAI-compatible API that both Groq and Gemini offer (free tiers).
If the main model fails (rate limit, outage, retired model) we try the fallback model; if that fails too,
the caller switches to the rule-based planner. The demo never dies because of the LLM."""
import logging

from openai import AsyncOpenAI

from ..core.config import settings

log = logging.getLogger("biteback.llm")


class LLMUnavailable(Exception):
    pass


_client = None


def client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=settings.LLM_API_KEY, base_url=settings.LLM_BASE_URL, timeout=30, max_retries=1)
    return _client


_last_good_model = None


async def chat(messages: list, tools: list):
    """Returns (message, model_used). Raises LLMUnavailable."""
    global _last_good_model
    if not settings.LLM_ENABLED:
        raise LLMUnavailable("no LLM key configured")
    models = [m for m in dict.fromkeys([_last_good_model, settings.LLM_MODEL, settings.LLM_FALLBACK_MODEL]) if m]
    errors = []
    for model in models:
        try:
            resp = await client().chat.completions.create(
                model=model, messages=messages, tools=tools or None, tool_choice="auto" if tools else None,
                temperature=0.1, max_tokens=1200,
            )
            _last_good_model = model
            return resp.choices[0].message, model
        except Exception as e:  # rate limit, bad model name, network...
            log.warning("LLM %s failed: %s", model, e)
            errors.append(f"{model}: {type(e).__name__}: {str(e)[:160]}")
    raise LLMUnavailable(" | ".join(errors))
