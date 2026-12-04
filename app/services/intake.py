"""Family side: find or open a case for each chat and hand every message to the agent."""
import asyncio
from typing import Optional

from sqlmodel import select

from ..agent import orchestrator as agent
from ..agent.tools import save
from ..agent.trace import log_event
from ..channels import messaging
from ..core.database import get_session
from ..models import ACTIVE_STATES, REPORTED, TRIAGING, Case

_background: set[asyncio.Task] = set()


def spawn(coro) -> None:
    task = asyncio.create_task(coro)
    _background.add(task)
    task.add_done_callback(_background.discard)


# ---------------------------------------------------------------- family side
def find_or_create_case(channel: str, chat_id: str, case_id: Optional[int] = None) -> Case:
    with get_session() as s:
        if case_id:
            c = s.get(Case, case_id)
            if c and c.status in ACTIVE_STATES:
                return c
        c = s.exec(select(Case).where(Case.channel == channel, Case.chat_id == chat_id,
                                      Case.status.in_(ACTIVE_STATES)).order_by(Case.id.desc())).first()
        if c:
            return c
    c = save(Case(channel=channel, chat_id=chat_id))
    log_event(c.id, "system", reason=f"new case {c.code} opened ({channel})")
    return c


async def family_message(channel: str, chat_id: str, *, text: Optional[str] = None, lat: Optional[float] = None,
                         lng: Optional[float] = None, source: str = "text", case_id: Optional[int] = None,
                         wait: bool = False) -> Case:
    c = find_or_create_case(channel, chat_id, case_id)
    if lat is not None and lng is not None:
        messaging.record_inbound("family", f"📍 location pin {lat:.4f}, {lng:.4f}", case_id=c.id, channel=channel,
                                 chat_id=chat_id)
        if c.lat is None:
            c.lat, c.lng, c.location_text = float(lat), float(lng), "shared location pin"
            if c.status == REPORTED:
                c.status = TRIAGING
            save(c)
        trigger = {"type": "family_location", "lat": lat, "lng": lng}
    else:
        label = "🎤 (voice, transcribed) " if source == "voice" else ""
        messaging.record_inbound("family", label + (text or ""), case_id=c.id, channel=channel, chat_id=chat_id)
        trigger = {"type": "family_message", "text": text or "", "source": source}
    if wait:
        await agent.run_turn(c.id, trigger)
    else:
        spawn(agent.run_turn(c.id, trigger))
    return c
