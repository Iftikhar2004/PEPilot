"""Tests run fully offline: temp SQLite DB, no LLM key (rule-based planner), no Telegram."""
import os
import tempfile

_db = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ.update({"DATABASE_URL": f"sqlite:///{_db}", "LLM_ENABLED": "false", "TELEGRAM_MODE": "off",
                   "GROQ_API_KEY": "", "GEMINI_API_KEY": "", "TELEGRAM_BOT_TOKEN": "", "DASHBOARD_PASSWORD": "",
                   "STOCK_REPLY_TIMEOUT_SEC": "120", "DEMO_MODE": "true"})
