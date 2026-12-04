"""Check that your .env keys work, before the demo.   Run:  python scripts/check_setup.py

- lists the models your LLM key can use
- makes one real tool call with LLM_MODEL and LLM_FALLBACK_MODEL
- checks the Telegram bot token
Never prints your keys."""
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import settings  # noqa: E402

OK, BAD, WARN = "\033[92m✔\033[0m", "\033[91m✘\033[0m", "\033[93m!\033[0m"

PING_TOOL = [{"type": "function", "function": {
    "name": "record_age", "description": "Save the patient's age.",
    "parameters": {"type": "object", "properties": {"age": {"type": "integer"}}, "required": ["age"]}}}]


async def check_llm() -> None:
    from openai import AsyncOpenAI
    print(f"\nLLM provider: {settings.LLM_PROVIDER}  ({settings.LLM_BASE_URL})")
    if not settings.LLM_API_KEY:
        print(f" {BAD} no API key. Put GROQ_API_KEY (or GEMINI_API_KEY with LLM_PROVIDER=gemini) in .env")
        return
    client = AsyncOpenAI(api_key=settings.LLM_API_KEY, base_url=settings.LLM_BASE_URL, timeout=30)
    try:
        models = sorted(m.id for m in (await client.models.list()).data)
        print(f" {OK} key works. {len(models)} models available, e.g.:")
        for m in models[:40]:
            print("    -", m)
    except Exception as e:
        print(f" {BAD} could not list models: {str(e)[:200]}")
        return
    for model in [settings.LLM_MODEL, settings.LLM_FALLBACK_MODEL]:
        try:
            r = await client.chat.completions.create(
                model=model, tools=PING_TOOL, tool_choice="auto", temperature=0,
                messages=[{"role": "user", "content": "Mere bete ki umar 8 saal hai. Save the age with the tool."}])
            tc = r.choices[0].message.tool_calls
            if tc:
                print(f" {OK} {model}: tool call works -> {tc[0].function.name}({json.loads(tc[0].function.arguments)})")
            else:
                print(f" {WARN} {model}: answered without calling the tool (pick another model)")
        except Exception as e:
            print(f" {BAD} {model}: {str(e)[:200]}")


async def check_voice() -> None:
    print("\nUrdu voice notes (Groq Whisper):", f"{OK} enabled ({settings.STT_MODEL})" if settings.GROQ_API_KEY
          else f"{WARN} disabled (needs GROQ_API_KEY); families can still type")


async def check_telegram() -> None:
    from app.channels import telegram
    print(f"\nTelegram (mode: {settings.TELEGRAM_MODE})")
    if not settings.TELEGRAM_BOT_TOKEN:
        print(f" {WARN} no TELEGRAM_BOT_TOKEN: the dashboard simulator still works")
        return
    try:
        me = await telegram.call("getMe")
        print(f" {OK} bot works: @{me['username']}  (open https://t.me/{me['username']} and press Start)")
    except Exception as e:
        print(f" {BAD} token rejected: {str(e)[:150]}")
    if settings.TELEGRAM_MODE == "webhook" and not settings.PUBLIC_BASE_URL:
        print(f" {BAD} webhook mode needs PUBLIC_BASE_URL")


async def main() -> None:
    await check_llm()
    await check_voice()
    await check_telegram()
    print()


if __name__ == "__main__":
    asyncio.run(main())
