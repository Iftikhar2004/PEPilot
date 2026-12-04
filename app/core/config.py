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


def _str(name: str, default: str = "") -> str:
    """Blank values in .env (e.g. 'DATABASE_URL=') fall back to the default."""
    v = os.getenv(name)
    return v.strip() if v and v.strip() else default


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
        # Which provider the agent tries first; the other one (if it has a key) is the backup.
        self.LLM_PROVIDER = _str("LLM_PROVIDER", "groq").lower()
        self.GROQ_API_KEY = _str("GROQ_API_KEY")
        self.GROQ_MODEL = _str("GROQ_MODEL", "openai/gpt-oss-120b")
        self.GROQ_BACKUP_MODEL = _str("GROQ_BACKUP_MODEL", "llama-3.3-70b-versatile")
        self.GEMINI_API_KEY = _str("GEMINI_API_KEY")
        self.GEMINI_MODEL = _str("GEMINI_MODEL", "gemini-2.5-flash")
        self.LLM_ENABLED = _bool("LLM_ENABLED", True) and bool(self.llm_chain)

        # Speech-to-text for Urdu voice notes (Groq's hosted Whisper, free tier)
        self.STT_MODEL = _str("STT_MODEL", "whisper-large-v3")

        # WhatsApp Cloud API (Meta, official). Free test number can message up to 5 allow-listed phones.
        self.WHATSAPP_TOKEN = _str("WHATSAPP_TOKEN")
        self.WHATSAPP_PHONE_NUMBER_ID = _str("WHATSAPP_PHONE_NUMBER_ID")
        self.WHATSAPP_VERIFY_TOKEN = _str("WHATSAPP_VERIFY_TOKEN")  # any string; Meta echoes it when verifying the webhook
        self.WHATSAPP_APP_SECRET = _str("WHATSAPP_APP_SECRET")  # verifies Meta's X-Hub-Signature-256 on every webhook
        self.WHATSAPP_API_VERSION = _str("WHATSAPP_API_VERSION", "v25.0")
        self.COORDINATOR_WHATSAPP = _str("COORDINATOR_WHATSAPP")  # e.g. 923001234567 (must be allow-listed in test mode)

        self.TELEGRAM_BOT_TOKEN = _str("TELEGRAM_BOT_TOKEN", "")
        # polling = no public URL needed (local dev); webhook = deployed; off = dashboard simulator only
        self.TELEGRAM_MODE = _str("TELEGRAM_MODE", "polling").lower()
        self.TELEGRAM_WEBHOOK_SECRET = _str("TELEGRAM_WEBHOOK_SECRET", "")
        self.PUBLIC_BASE_URL = _str("PUBLIC_BASE_URL", "").rstrip("/")
        self.COORDINATOR_CHAT_ID = _str("COORDINATOR_CHAT_ID", "")

        self.DATABASE_URL = _str("DATABASE_URL", f"sqlite:///{ROOT / 'pepilot.db'}")
        self.STOCK_REPLY_TIMEOUT_SEC = _int("STOCK_REPLY_TIMEOUT_SEC", 120)
        self.MAX_TOOL_CALLS_PER_TURN = _int("MAX_TOOL_CALLS_PER_TURN", 12)
        self.DEMO_MODE = _bool("DEMO_MODE", True)
        self.DASHBOARD_PASSWORD = _str("DASHBOARD_PASSWORD", "")

    @property
    def llm_chain(self) -> list[dict]:
        """Ordered (provider, model) attempts: primary model, backup model, then the other provider."""
        groq = [{"provider": "groq", "key": self.GROQ_API_KEY, "model": m}
                for m in dict.fromkeys([self.GROQ_MODEL, self.GROQ_BACKUP_MODEL]) if m] if self.GROQ_API_KEY else []
        gemini = [{"provider": "gemini", "key": self.GEMINI_API_KEY, "model": self.GEMINI_MODEL}] if self.GEMINI_API_KEY else []
        chain = gemini + groq if self.LLM_PROVIDER == "gemini" else groq + gemini
        for c in chain:
            c["base_url"] = PROVIDERS[c["provider"]]["base_url"]
        return chain

    @property
    def whatsapp_enabled(self) -> bool:
        return bool(self.WHATSAPP_TOKEN and self.WHATSAPP_PHONE_NUMBER_ID)

    def channel_enabled(self, channel: str) -> bool:
        return {"whatsapp": self.whatsapp_enabled, "telegram": self.telegram_enabled}.get(channel, False)

    @property
    def telegram_enabled(self) -> bool:
        return bool(self.TELEGRAM_BOT_TOKEN) and self.TELEGRAM_MODE in {"polling", "webhook"}


settings = Settings()
