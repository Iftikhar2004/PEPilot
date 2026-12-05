"""Tests run fully offline: temp SQLite DB, no real LLM (tests/fake_llm.py scripts the model), no WhatsApp network."""
import os
import tempfile

_db = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ.update({"DATABASE_URL": f"sqlite:///{_db}", "LLM_ENABLED": "false",
                   "GROQ_API_KEY": "", "GEMINI_API_KEY": "", "WHATSAPP_TOKEN": "", "WHATSAPP_ALLOWED_NUMBERS": "", "DASHBOARD_PASSWORD": "",
                   "STOCK_REPLY_TIMEOUT_SEC": "120", "DEMO_MODE": "true"})
