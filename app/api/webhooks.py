"""Messaging webhooks. WhatsApp: Meta's verify handshake + X-Hub-Signature-256 check.
Telegram (deployed mode): secret-token header check."""
import json
import secrets

from fastapi import APIRouter, Header, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse

from ..channels import whatsapp
from ..channels.telegram_router import handle_telegram_update
from ..channels.whatsapp_router import handle_whatsapp_payload
from ..core.config import settings
from ..services.intake import spawn

router = APIRouter()


@router.get("/webhooks/whatsapp", response_class=PlainTextResponse)
def whatsapp_verify(mode: str = Query(None, alias="hub.mode"), token: str = Query(None, alias="hub.verify_token"),
                    challenge: str = Query("", alias="hub.challenge")):
    """Meta calls this once when you save the webhook URL in the app dashboard."""
    if mode == "subscribe" and settings.WHATSAPP_VERIFY_TOKEN and secrets.compare_digest(
            (token or "").encode(), settings.WHATSAPP_VERIFY_TOKEN.encode()):
        return challenge
    raise HTTPException(403, "verification failed")


@router.post("/webhooks/whatsapp")
async def whatsapp_webhook(request: Request, x_hub_signature_256: str | None = Header(default=None)):
    raw = await request.body()
    if not whatsapp.verify_signature(raw, x_hub_signature_256):
        raise HTTPException(403, "bad signature")
    spawn(handle_whatsapp_payload(json.loads(raw or b"{}")))  # answer Meta fast; work continues in background
    return {"ok": True}


@router.post("/webhooks/telegram")
async def telegram_webhook(request: Request, x_telegram_bot_api_secret_token: str | None = Header(default=None)):
    if settings.TELEGRAM_WEBHOOK_SECRET and not secrets.compare_digest(
            (x_telegram_bot_api_secret_token or "").encode(), settings.TELEGRAM_WEBHOOK_SECRET.encode()):
        raise HTTPException(403, "bad secret")
    spawn(handle_telegram_update(await request.json()))  # answer Telegram fast; work continues in background
    return {"ok": True}
