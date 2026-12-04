"""Channel-neutral inbound handling. The WhatsApp webhook and the web chat only parse their own input and call
these functions, so commands, family messages, voice notes, locations and stock-check buttons behave the same
on both channels."""
import logging
from typing import Awaitable, Callable, Optional

from sqlmodel import select

from ..agent.trace import log_event
from ..content.templates import render
from ..core import events as bus
from ..core.config import settings
from ..core.database import get_session
from ..models import ACTIVE_STATES, COMPLETED, Case, Facility
from ..services.intake import family_message, find_or_create_case
from ..services.stock_race import stock_reply
from . import messaging, speech, whatsapp

log = logging.getLogger("pepilot.inbound")


async def reply(channel: str, chat_id: str, text: str) -> None:
    """Direct reply that is not part of a case (commands, help)."""
    try:
        if channel == "whatsapp":
            await whatsapp.send_message(chat_id, text)
        elif channel == "web":
            messaging.reply_text(channel, chat_id, text)
    except Exception as e:
        log.warning("reply failed on %s: %s", channel, e)


def facility_for(channel: str, chat_id: str) -> Optional[Facility]:
    with get_session() as s:
        return s.exec(select(Facility).where(Facility.focal_channel == channel, Facility.focal_chat_id == chat_id)).first()


def _echo(channel: str, chat_id: str, text: str) -> None:
    """Web chat shows the user's own non-case messages (commands); WhatsApp shows them natively."""
    if channel == "web":
        messaging.record_inbound("system", text, channel=channel, chat_id=chat_id)


async def on_text(channel: str, chat_id: str, text: str) -> None:
    text = (text or "").strip()
    cmd = text.lower().lstrip("/")
    is_command = cmd.startswith("facility") or cmd in ("whoami", "start", "help", "new")
    if is_command or facility_for(channel, chat_id):
        _echo(channel, chat_id, text)
    if cmd.startswith("facility"):
        await bind_facility(channel, chat_id, text)
        return
    if cmd == "whoami":
        await reply(channel, chat_id, f"Your {channel} id: {chat_id}")
        return
    bound = facility_for(channel, chat_id)
    if bound:
        await reply(channel, chat_id, f"This chat is the stock contact for {bound.name}. Use the buttons on stock "
                                      "checks. Send 'facility off' to unlink.")
        return
    if cmd in ("start", "help"):
        await reply(channel, chat_id, render("welcome"))
        return
    if cmd == "new":
        with get_session() as s:
            for c in s.exec(select(Case).where(Case.channel == channel, Case.chat_id == chat_id,
                                               Case.status.in_(ACTIVE_STATES))).all():
                c.status = COMPLETED
                s.add(c)
            s.commit()
        await reply(channel, chat_id, "New case started. Describe what happened.")
        return
    if text:
        await family_message(channel, chat_id, text=text)


async def on_location(channel: str, chat_id: str, lat: float, lng: float) -> None:
    if facility_for(channel, chat_id):
        return
    await family_message(channel, chat_id, lat=lat, lng=lng)


async def on_voice(channel: str, chat_id: str, fetch_audio: Callable[[], Awaitable[bytes]], filename: str) -> None:
    if facility_for(channel, chat_id):
        return
    try:
        transcript = await speech.transcribe(await fetch_audio(), filename)
    except Exception as e:
        log.warning("voice failed: %s", e)
        c = find_or_create_case(channel, chat_id)
        messaging.record_inbound("family", "🎤 voice note (could not transcribe)", case_id=c.id, channel=channel,
                                 chat_id=chat_id)
        log_event(c.id, "error", reason=f"speech-to-text failed: {str(e)[:150]}")
        await messaging.send("family", "voice_failed", case=c)
        return
    await family_message(channel, chat_id, text=transcript, source="voice")


async def on_button(channel: str, chat_id: str, data: str) -> str:
    """Stock-check buttons. Only the facility's own linked phone may answer for it."""
    if not data.startswith("stock:"):
        return "Unknown button"
    try:
        _, race_id, fac_id, answer = data.split(":")
    except ValueError:
        return "Unknown button"
    with get_session() as s:
        fac = s.get(Facility, int(fac_id))
    if not fac or fac.focal_channel != channel or fac.focal_chat_id != chat_id:
        return "Not authorised for this facility"
    res = await stock_reply(int(race_id), int(fac_id), answer, channel=channel)
    return "Recorded ✔" if res.get("ok") else res.get("note", res.get("error", "Error"))


async def bind_facility(channel: str, chat_id: str, text: str) -> None:
    """Demo only: 'facility A' makes this phone the stock contact of facility A; 'facility off' unlinks."""
    parts = text.split()
    code = parts[1].upper() if len(parts) > 1 else ""
    if not settings.DEMO_MODE:
        await reply(channel, chat_id, "Facility linking is only available in demo mode.")
        return
    with get_session() as s:
        for other in s.exec(select(Facility).where(Facility.focal_channel == channel,
                                                   Facility.focal_chat_id == chat_id)).all():
            other.focal_channel = other.focal_chat_id = None
            s.add(other)
        fac = s.exec(select(Facility).where(Facility.code == code, Facility.is_referral == False)).first()  # noqa: E712
        if fac:
            fac.focal_channel, fac.focal_chat_id = channel, chat_id
            s.add(fac)
        s.commit()
    if code == "OFF":
        await reply(channel, chat_id, "Unlinked. This phone now acts as a family phone.")
    elif fac:
        await reply(channel, chat_id, render("facility_bound", place=fac.name))
    else:
        await reply(channel, chat_id, "Usage: facility A   (codes A–L)   or   facility off")
    bus.publish({"type": "facility"})
