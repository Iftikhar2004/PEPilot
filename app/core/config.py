"""All settings come from environment variables (.env locally, dashboard env vars when deployed).
Nothing secret is hardcoded here."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]  # project root (where .env lives)
load_dotenv(ROOT / ".env")


def _bool(name: str, default: bool) -> bool:
    v = os.getenv(name)
    return default if v is None or v == "" else v.strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    v = os.getenv(name)
    return default if not v else int(v)


PROVIDERS = {
    # Both speak the OpenAI chat-completions + tools format, so one code path serves both.
    "groq": {"base_url": "https://api.groq.com/openai/v1", "key_env": "GROQ_API_KEY"},
    "gemini": {"base_url": "https://generativelanguage.googleapis.com/v1beta/openai/", "key_env": "GEMINI_API_KEY"},
}


class Settings:
    def __init__(self) -> None:
        self.LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq").strip().lower()
        preset = PROVIDERS.get(self.LLM_PROVIDER, PROVIDERS["groq"])
        self.LLM_BASE_URL = os.getenv("LLM_BASE_URL") or preset["base_url"]
        self.LLM_API_KEY = os.getenv(preset["key_env"], "").strip()
        self.LLM_MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-120b").strip()
        self.LLM_FALLBACK_MODEL = os.getenv("LLM_FALLBACK_MODEL", "llama-3.3-70b-versatile").strip()
        self.LLM_ENABLED = _bool("LLM_ENABLED", True) and bool(self.LLM_API_KEY)

        # Speech-to-text for Urdu voice notes (Groq's hosted Whisper, free tier)
        self.GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
        self.STT_MODEL = os.getenv("STT_MODEL", "whisper-large-v3").strip()

        self.TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        # polling = no public URL needed (local dev); webhook = deployed; off = dashboard simulator only
        self.TELEGRAM_MODE = os.getenv("TELEGRAM_MODE", "polling").strip().lower()
        self.TELEGRAM_WEBHOOK_SECRET = os.getenv("TELEGRAM_WEBHOOK_SECRET", "").strip()
        self.PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/")
        self.COORDINATOR_CHAT_ID = os.getenv("COORDINATOR_CHAT_ID", "").strip()

        self.DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{ROOT / 'biteback.db'}")
        self.STOCK_REPLY_TIMEOUT_SEC = _int("STOCK_REPLY_TIMEOUT_SEC", 120)
        self.MAX_TOOL_CALLS_PER_TURN = _int("MAX_TOOL_CALLS_PER_TURN", 12)
        self.DEMO_MODE = _bool("DEMO_MODE", True)
        self.DASHBOARD_PASSWORD = os.getenv("DASHBOARD_PASSWORD", "").strip()

    @property
    def telegram_enabled(self) -> bool:
        return bool(self.TELEGRAM_BOT_TOKEN) and self.TELEGRAM_MODE in {"polling", "webhook"}


settings = Settings()
