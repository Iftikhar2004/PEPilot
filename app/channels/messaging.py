"""One place to send messages. WhatsApp phones get them through the Cloud API; web-chat phones read them from
the database (the chat page polls); otherwise they appear in the dashboard simulator. Every message is stored,
so the run log shows exactly what each person received."""
import asyncio
import json
import logging
from typing import Optional

from ..content.templates import render
from ..core import events as bus
from ..core.config import settings
from ..core.database import get_session
from ..models import Case, Facility, Message
from . import whatsapp

log = logging.getLogger("pepilot.messaging")


def message_dict(m: Message) -> dict:
    return {
        "id": m.id, "case_id": m.case_id, "facility_id": m.facility_id, "party": m.party, "direction": m.direction,
        "channel": m.channel, "template_id": m.template_id, "text": m.text,
        "buttons": json.loads(m.buttons) if m.buttons else None, "delivered": m.delivered, "error": m.error,
        "created_at": m.created_at,
    }


def _store(m: Message) -> Message:
    with get_session() as s:
        s.add(m)
        s.commit()
        s.refresh(m)
    bus.publish({"type": "message", "message": message_dict(m)})
    return m


async def _deliver_whatsapp(chat_id: str, text: str, buttons=None,
                            request_location=False) -> tuple[bool, Optional[str]]:
    error = None
    for attempt in range(2):  # retry once with backoff (PRD §7)
        try:
            await whatsapp.send_message(chat_id, text, buttons=buttons, request_location=request_location)
            return True, None
        except whatsapp.WhatsAppError as e:
            error = str(e)
            if e.code in (131047, 131030):  # outside 24h window / number not allow-listed: retrying won't help
                break
        except Exception as e:
            error = str(e)
        log.warning("WhatsApp send failed (attempt %s): %s", attempt + 1, error)
        await asyncio.sleep(1.5)
    return False, error


async def send(party: str, template_id, *, case: Optional[Case] = None, facility: Optional[Facility] = None,
               buttons: Optional[list] = None, request_location: bool = False, **params) -> Message:
    """template_id may be one id or a list of ids (combined into one message)."""
    ids = template_id if isinstance(template_id, list) else [template_id]
    text = "\n\n— — —\n\n".join(render(t, **params) for t in ids)
    template_id = "+".join(ids)
    channel, chat_id = "sim", None
    if party == "family" and case is not None:
        channel, chat_id = case.channel, case.chat_id
    elif party == "facility" and facility is not None and facility.focal_chat_id:
        channel, chat_id = facility.focal_channel or "web", facility.focal_chat_id
    elif party == "coordinator" and settings.COORDINATOR_WHATSAPP:
        channel, chat_id = "whatsapp", settings.COORDINATOR_WHATSAPP

    delivered, error = True, None
    if channel == "whatsapp" and chat_id and settings.whatsapp_enabled:
        delivered, error = await _deliver_whatsapp(chat_id, text, buttons=buttons, request_location=request_location)
    elif channel == "whatsapp":
        channel = "sim"  # WhatsApp not configured: fall back to the dashboard simulator
    # channel "web": stored only; the web chat page fetches its own messages
    if error:
        log.warning("message to %s not delivered: %s", party, error)

    return _store(Message(case_id=case.id if case else None, facility_id=facility.id if facility else None,
                          party=party, direction="out", channel=channel, chat_id=chat_id, template_id=template_id,
                          text=text, buttons=json.dumps(buttons, ensure_ascii=False) if buttons else None,
                          delivered=delivered, error=(error or "")[:300] or None))


def reply_text(channel: str, chat_id: str, text: str) -> Message:
    """Store a direct reply (commands, help) for a web-chat phone."""
    return _store(Message(party="system", direction="out", channel=channel, chat_id=chat_id, text=text))


def record_inbound(party: str, text: str, *, case_id: Optional[int] = None, facility_id: Optional[int] = None,
                   channel: str = "sim", chat_id: Optional[str] = None) -> Message:
    return _store(Message(case_id=case_id, facility_id=facility_id, party=party, direction="in", channel=channel,
                          chat_id=chat_id, text=text))
