"""All settings come from environment variables (.env locally, dashboard env vars when deployed).
Nothing secret is hardcoded here."""
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[3]  # project root (where .env lives): src/pepilot/core -> root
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
        # comma-separated; each Groq model has its own free per-minute limit
        self.GROQ_BACKUP_MODEL = _str("GROQ_BACKUP_MODEL", "openai/gpt-oss-20b")
        self.GEMINI_API_KEY = _str("GEMINI_API_KEY")
        self.GEMINI_MODEL = _str("GEMINI_MODEL", "gemini-3.8-flash")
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
        # Free test mode: only these numbers are answered (comma-separated, digits only). Empty = answer everyone.
        self.WHATSAPP_ALLOWED_NUMBERS = {n.strip().lstrip("+").replace(" ", "")
                                         for n in _str("WHATSAPP_ALLOWED_NUMBERS").split(",") if n.strip()}

        self.PUBLIC_BASE_URL = _str("PUBLIC_BASE_URL", "").rstrip("/")

        self.DATABASE_URL = _str("DATABASE_URL", f"sqlite:///{ROOT / 'pepilot.db'}")
        self.STOCK_REPLY_TIMEOUT_SEC = _int("STOCK_REPLY_TIMEOUT_SEC", 120)
        self.MAX_TOOL_CALLS_PER_TURN = _int("MAX_TOOL_CALLS_PER_TURN", 12)
        self.DEMO_MODE = _bool("DEMO_MODE", True)
        # second safety detector (LLM classifier) after the keyword guards; it can only ADD escalations
        self.SAFETY_CLASSIFIER = _bool("SAFETY_CLASSIFIER", True)
        # a small model is enough for two labels and keeps the agent model's quota free
        self.SAFETY_CLASSIFIER_MODEL = _str("SAFETY_CLASSIFIER_MODEL", "openai/gpt-oss-20b")
        self.DASHBOARD_PASSWORD = _str("DASHBOARD_PASSWORD", "")
        # Locks the actions that change or spend the shared demo (reset, demo clock, evaluation run). Empty = open.
        self.ADMIN_PASSWORD = _str("ADMIN_PASSWORD", "")
        # signs clinician approval links; random per run unless set (links then survive restarts)
        self.SECRET_KEY = _str("SECRET_KEY") or secrets.token_hex(32)

    @property
    def classifier_chain(self) -> list[dict]:
        """The safety classifier's model first, then the normal chain as fallback."""
        chain = self.llm_chain
        first = [c for c in chain if c["model"] == self.SAFETY_CLASSIFIER_MODEL][:1]
        return first + [c for c in chain if c not in first]

    @property
    def llm_chain(self) -> list[dict]:
        """Ordered (provider, model) attempts: primary model, backup model, then the other provider."""
        groq = [{"provider": "groq", "key": self.GROQ_API_KEY, "model": m}
                for m in dict.fromkeys([self.GROQ_MODEL, *self.GROQ_BACKUP_MODEL.split(",")]) if m.strip()] \
            if self.GROQ_API_KEY else []
        for g in groq:
            g["model"] = g["model"].strip()
        gemini = [{"provider": "gemini", "key": self.GEMINI_API_KEY, "model": self.GEMINI_MODEL}] if self.GEMINI_API_KEY else []
        chain = gemini + groq if self.LLM_PROVIDER == "gemini" else groq + gemini
        for c in chain:
            c["base_url"] = PROVIDERS[c["provider"]]["base_url"]
        return chain

    @property
    def whatsapp_enabled(self) -> bool:
        return bool(self.WHATSAPP_TOKEN and self.WHATSAPP_PHONE_NUMBER_ID)



settings = Settings()
