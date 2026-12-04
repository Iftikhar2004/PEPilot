"""Check that your .env keys work, before the demo.   Run:  .venv/bin/python scripts/check_setup.py

- lists the models each AI key can use
- makes one real tool call with every model in the chain (primary -> backup -> other provider)
- checks the Telegram bot token
Never prints your keys."""
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from openai import AsyncOpenAI  # noqa: E402

from app.core.config import PROVIDERS, settings  # noqa: E402

OK, BAD, WARN = "\033[92m✔\033[0m", "\033[91m✘\033[0m", "\033[93m!\033[0m"
PING_TOOL = [{"type": "function", "function": {
    "name": "record_age", "description": "Save the patient's age.",
    "parameters": {"type": "object", "properties": {"age": {"type": "integer"}}, "required": ["age"]}}}]


async def list_models(provider: str, key: str) -> None:
    if not key:
        print(f" {WARN} {provider}: no key in .env")
        return
    try:
        client = AsyncOpenAI(api_key=key, base_url=PROVIDERS[provider]["base_url"], timeout=30)
        models = sorted(m.id for m in (await client.models.list()).data)
        print(f" {OK} {provider} key works. Models you can put in .env:")
        for m in models[:40]:
            print("    -", m)
    except Exception as e:
        print(f" {BAD} {provider}: {str(e)[:200]}")


async def check_llm() -> None:
    print("\nAI keys")
    await list_models("groq", settings.GROQ_API_KEY)
    await list_models("gemini", settings.GEMINI_API_KEY)
    chain = settings.llm_chain
    print("\nAgent model chain (tried in order, then a human):")
    if not chain:
        print(f" {BAD} empty: add GROQ_API_KEY (and ideally GEMINI_API_KEY) to .env")
    for a in chain:
        name = f"{a['provider']}/{a['model']}"
        try:
            client = AsyncOpenAI(api_key=a["key"], base_url=a["base_url"], timeout=30)
            r = await client.chat.completions.create(
                model=a["model"], tools=PING_TOOL, tool_choice="auto", temperature=0,
                messages=[{"role": "user", "content": "Mere bete ki umar 8 saal hai. Save the age with the tool."}])
            tc = r.choices[0].message.tool_calls
            if tc:
                print(f" {OK} {name}: tool calling works -> {tc[0].function.name}({json.loads(tc[0].function.arguments)})")
            else:
                print(f" {WARN} {name}: answered without calling the tool (choose another model)")
        except Exception as e:
            print(f" {BAD} {name}: {str(e)[:200]}")


async def check_telegram() -> None:
    from app.channels import telegram
    print(f"\nTelegram (mode: {settings.TELEGRAM_MODE})")
    if not settings.TELEGRAM_BOT_TOKEN:
        print(f" {WARN} no TELEGRAM_BOT_TOKEN: only the dashboard phone simulator will work")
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
    print("\nUrdu voice notes (Groq Whisper):", f"{OK} enabled ({settings.STT_MODEL})" if settings.GROQ_API_KEY
          else f"{WARN} disabled (needs GROQ_API_KEY)")
    await check_telegram()
    print()


if __name__ == "__main__":
    asyncio.run(main())
