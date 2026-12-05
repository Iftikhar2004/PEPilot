"""Parses WhatsApp Cloud API webhook payloads and hands them to the channel-neutral handlers in inbound.py."""
import logging
from collections import deque

from ..core.config import settings
from . import inbound, whatsapp

log = logging.getLogger("pepilot.whatsapp")
CHANNEL = "whatsapp"
_seen: deque[str] = deque(maxlen=2000)  # Meta may deliver the same webhook more than once


async def handle_whatsapp_payload(payload: dict) -> None:
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            for msg in change.get("value", {}).get("messages", []) or []:
                if msg.get("id") in _seen:
                    continue
                _seen.append(msg.get("id"))
                try:
                    await _handle_message(msg)
                except Exception:
                    log.exception("WhatsApp message handler crashed")


async def _handle_message(msg: dict) -> None:
    chat_id = msg["from"]  # the sender's WhatsApp number, e.g. 923001234567
    if settings.WHATSAPP_ALLOWED_NUMBERS and chat_id not in settings.WHATSAPP_ALLOWED_NUMBERS:
        log.info("ignoring WhatsApp message from a number outside the test allow-list")
        return
    kind = msg.get("type")
    if msg.get("id"):
        await whatsapp.mark_read(msg["id"])
    if kind == "text":
        await inbound.on_text(CHANNEL, chat_id, msg["text"]["body"])
    elif kind == "interactive":
        it = msg["interactive"]
        data = (it.get("button_reply") or it.get("list_reply") or {}).get("id", "")
        await inbound.on_button(CHANNEL, chat_id, data)
    elif kind == "button":  # quick-reply button on a template message
        await inbound.on_button(CHANNEL, chat_id, msg["button"].get("payload", ""))
    elif kind == "location":
        await inbound.on_location(CHANNEL, chat_id, msg["location"]["latitude"], msg["location"]["longitude"])
    elif kind in ("audio", "voice"):
        media_id = msg[kind]["id"]
        await inbound.on_voice(CHANNEL, chat_id, lambda: whatsapp.download_media(media_id), "voice.ogg")
    else:
        await inbound.reply(CHANNEL, chat_id, "Please send text, a voice note or your location. / براہِ کرم پیغام، "
                                              "وائس نوٹ یا لوکیشن بھیجیں۔")
