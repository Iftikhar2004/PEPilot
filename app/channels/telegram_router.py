"""Turns raw Telegram updates into family messages, facility stock replies and demo commands."""
import logging

from sqlmodel import select

from ..agent.trace import log_event
from ..content.templates import render
from ..core import events as bus
from ..core.config import settings
from ..core.database import get_session
from ..models import ACTIVE_STATES, COMPLETED, Case, Facility
from ..services.intake import family_message, find_or_create_case
from ..services.stock_race import stock_reply
from . import messaging, speech, telegram

log = logging.getLogger("biteback.telegram")


async def handle_telegram_update(u: dict) -> None:
    if "callback_query" in u:
        cq = u["callback_query"]
        data = cq.get("data", "")
        chat_id = str(cq["message"]["chat"]["id"])
        if data.startswith("stock:"):
            _, race_id, fac_id, ans = data.split(":")
            with get_session() as s:
                fac = s.get(Facility, int(fac_id))
            if not fac or fac.focal_chat_id != chat_id:  # only the facility's own contact may answer
                await telegram.answer_callback(cq["id"], "Not authorised for this facility")
                return
            res = await stock_reply(int(race_id), int(fac_id), ans, channel="telegram")
            await telegram.answer_callback(cq["id"], "Recorded ✔" if res.get("ok") else res.get("note", "Error"))
            await telegram.clear_buttons(chat_id, cq["message"]["message_id"])
        return

    msg = u.get("message")
    if not msg:
        return
    chat_id = str(msg["chat"]["id"])
    text = (msg.get("text") or "").strip()

    if text.startswith("/facility"):
        await _bind_facility(chat_id, text)
        return
    if text == "/whoami":  # setup helper: paste this id into COORDINATOR_CHAT_ID
        await telegram.send_message(chat_id, f"Your chat id: {chat_id}")
        return
    with get_session() as s:
        bound = s.exec(select(Facility).where(Facility.focal_chat_id == chat_id)).first()
    if bound:
        await telegram.send_message(chat_id, f"This chat is the stock contact for {bound.name}. Use the buttons on "
                                             "stock checks. Send /facility off to unlink.")
        return
    if text in ("/start", "/help"):
        await telegram.send_message(chat_id, render("welcome"))
        return
    if text == "/new":
        with get_session() as s:
            for c in s.exec(select(Case).where(Case.chat_id == chat_id, Case.status.in_(ACTIVE_STATES))).all():
                c.status = COMPLETED
                s.add(c)
            s.commit()
        await telegram.send_message(chat_id, "New case started. Describe what happened.")
        return
    if "location" in msg:
        await family_message("telegram", chat_id, lat=msg["location"]["latitude"], lng=msg["location"]["longitude"])
        return
    voice = msg.get("voice") or msg.get("audio")
    if voice:
        try:
            audio = await telegram.download_file(voice["file_id"])
            transcript = await speech.transcribe(audio)
        except Exception as e:
            log.warning("voice failed: %s", e)
            c = find_or_create_case("telegram", chat_id)
            messaging.record_inbound("family", "🎤 voice note (could not transcribe)", case_id=c.id,
                                     channel="telegram", chat_id=chat_id)
            log_event(c.id, "error", reason=f"speech-to-text failed: {str(e)[:150]}")
            await messaging.send("family", "voice_failed", case=c)
            return
        await family_message("telegram", chat_id, text=transcript, source="voice")
        return
    if text:
        await family_message("telegram", chat_id, text=text)


async def _bind_facility(chat_id: str, text: str) -> None:
    """Demo-only: '/facility A' makes this Telegram chat the stock contact of facility A; '/facility off' unlinks."""
    parts = text.split()
    code = parts[1].upper() if len(parts) > 1 else ""
    if not settings.DEMO_MODE:
        await telegram.send_message(chat_id, "Facility linking is only available in demo mode.")
        return
    with get_session() as s:
        for other in s.exec(select(Facility).where(Facility.focal_chat_id == chat_id)).all():
            other.focal_chat_id = None
            s.add(other)
        fac = s.exec(select(Facility).where(Facility.code == code, Facility.is_referral == False)).first()  # noqa: E712
        if fac:
            fac.focal_chat_id = chat_id
            s.add(fac)
        s.commit()
    if code == "OFF":
        await telegram.send_message(chat_id, "Unlinked. This chat now acts as a family phone.")
    elif fac:
        await telegram.send_message(chat_id, render("facility_bound", place=fac.name))
    else:
        await telegram.send_message(chat_id, "Usage: /facility A   (codes A–L)   or   /facility off")
    bus.publish({"type": "facility"})
