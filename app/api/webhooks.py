"""Telegram webhook (deployed mode). Verified with Telegram's secret-token header."""
import secrets

from fastapi import APIRouter, Header, HTTPException, Request

from ..channels.telegram_router import handle_telegram_update
from ..core.config import settings
from ..services.intake import spawn

router = APIRouter()


@router.post("/webhooks/telegram")
async def telegram_webhook(request: Request, x_telegram_bot_api_secret_token: str | None = Header(default=None)):
    if settings.TELEGRAM_WEBHOOK_SECRET and not secrets.compare_digest(
            (x_telegram_bot_api_secret_token or "").encode(), settings.TELEGRAM_WEBHOOK_SECRET.encode()):
        raise HTTPException(403, "bad secret")
    spawn(handle_telegram_update(await request.json()))  # answer Telegram fast; work continues in background
    return {"ok": True}
