"""WhatsApp Cloud API client (Meta's official API, called over plain HTTPS with httpx).

Free for the hackathon: Meta's test number can message up to 5 allow-listed phones. Free-form messages
(text, reply buttons, location request) can only be sent inside the 24-hour window after the user's last
message; production reminders outside that window need an approved utility template."""
import hashlib
import hmac
import logging
from typing import Optional

import httpx

from ..core.config import settings

log = logging.getLogger("pepilot.whatsapp")
GRAPH = "https://graph.facebook.com"
BODY_LIMIT = 1024  # interactive message body limit
TEXT_LIMIT = 4096


class WhatsAppError(Exception):
    def __init__(self, code, message):
        super().__init__(f"WhatsApp error {code}: {message}")
        self.code = code


def _headers() -> dict:
    return {"Authorization": f"Bearer {settings.WHATSAPP_TOKEN}"}


def _url(path: str) -> str:
    return f"{GRAPH}/{settings.WHATSAPP_API_VERSION}/{path}"


async def _post_message(payload: dict) -> dict:
    body = {"messaging_product": "whatsapp", "recipient_type": "individual", **payload}
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(_url(f"{settings.WHATSAPP_PHONE_NUMBER_ID}/messages"), json=body, headers=_headers())
    data = r.json()
    if r.status_code >= 400 or "error" in data:
        err = data.get("error", {})
        # 131047 = outside the 24h customer-service window (needs a template); 131030 = number not allow-listed
        raise WhatsAppError(err.get("code"), err.get("message"))
    return data


async def send_message(to: str, text: str, buttons: Optional[list] = None, request_location: bool = False) -> None:
    """buttons: rows of {"text", "data"} (the same shape the web chat renders); WhatsApp allows max 3 reply buttons, 20-char titles."""
    if buttons:
        flat = [b for row in buttons for b in row][:3]
        if len(text) > BODY_LIMIT:
            await _post_message({"to": to, "type": "text", "text": {"body": text[:TEXT_LIMIT]}})
            text = "👇"
        await _post_message({"to": to, "type": "interactive", "interactive": {
            "type": "button", "body": {"text": text[:BODY_LIMIT]},
            "action": {"buttons": [{"type": "reply", "reply": {"id": b["data"][:256], "title": b["text"][:20]}}
                                   for b in flat]}}})
    elif request_location:
        if len(text) > BODY_LIMIT:
            await _post_message({"to": to, "type": "text", "text": {"body": text[:TEXT_LIMIT]}})
            text = "📍 لوکیشن بھیجیں / Share your location"
        await _post_message({"to": to, "type": "interactive", "interactive": {
            "type": "location_request_message", "body": {"text": text[:BODY_LIMIT]},
            "action": {"name": "send_location"}}})
    else:
        await _post_message({"to": to, "type": "text", "text": {"preview_url": False, "body": text[:TEXT_LIMIT]}})


async def mark_read(message_id: str) -> None:
    try:
        await _post_message({"status": "read", "message_id": message_id})
    except Exception:
        pass  # blue ticks are cosmetic


async def download_media(media_id: str) -> bytes:
    async with httpx.AsyncClient(timeout=60) as client:
        meta = await client.get(_url(media_id), headers=_headers())
        meta.raise_for_status()
        r = await client.get(meta.json()["url"], headers=_headers())
        r.raise_for_status()
        return r.content


def verify_signature(raw_body: bytes, signature_header: Optional[str]) -> bool:
    """Meta signs every webhook with the app secret (X-Hub-Signature-256: sha256=<hex>)."""
    if not settings.WHATSAPP_APP_SECRET:
        return True  # not configured (local dev); set WHATSAPP_APP_SECRET in production
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = hmac.new(settings.WHATSAPP_APP_SECRET.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header.split("=", 1)[1])


async def check() -> dict:
    """Used by scripts/check_setup.py: returns the business number's display name/number."""
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get(_url(settings.WHATSAPP_PHONE_NUMBER_ID), headers=_headers(),
                             params={"fields": "display_phone_number,verified_name"})
    data = r.json()
    if "error" in data:
        raise WhatsAppError(data["error"].get("code"), data["error"].get("message"))
    return data
