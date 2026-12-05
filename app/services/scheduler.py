"""Clock ticker: stock-race timeouts, dose reminders, missed doses and no-reply escalation.
Reads the simulated clock, so the demo Time Machine can jump days ahead."""
import asyncio
import logging
from datetime import timedelta

from sqlmodel import select

from ..agent import orchestrator as agent
from ..agent.tools import do_escalate, fmt_date, save
from ..agent.trace import log_event
from ..channels import messaging
from ..core import clock
from ..core import events as bus
from ..core.database import get_session
from ..models import COURSE_ACTIVE, Case, Dose, Facility, Message, StockRace
from .intake import spawn

log = logging.getLogger("pepilot.scheduler")

# tick() is called by the background loop AND by the demo Time Machine. Its sends are awaited before a dose's new state
# is saved, so two overlapping ticks would both see the same dose as due and message the family twice.
_tick_lock = asyncio.Lock()


async def tick() -> None:
    async with _tick_lock:
        await _tick()


async def _tick() -> None:
    now = clock.now()
    # 1) stock races past their deadline
    with get_session() as s:
        expired = s.exec(select(StockRace).where(StockRace.status == "open", StockRace.deadline <= now)).all()
        for r in expired:
            r.status, r.fail_reason = "failed", "timeout: not every facility replied"
            s.add(r)
        s.commit()
    for r in expired:
        log_event(r.case_id, "system", reason=f"stock race #{r.round} timed out")
        spawn(agent.run_turn(r.case_id, {"type": "stock_race_failed", "why": "timeout"}))

    # 2) reminders + missed doses (only cases with an active course)
    with get_session() as s:
        rows = s.exec(select(Dose, Case).where(Dose.case_id == Case.id, Case.status == COURSE_ACTIVE)).all()
    for d, c in rows:
        with get_session() as s:
            fac = s.get(Facility, c.assigned_facility_id)
        place = fac.name if fac else "the facility"
        day = d.due_at.replace(hour=0, minute=0)
        eve, morning, missed_at = day - timedelta(hours=4), day + timedelta(hours=8), day + timedelta(hours=21)
        changed = False
        if d.status == "scheduled":
            if now >= missed_at:
                d.status, d.missed_asked_at, changed = "missed", now, True
                log_event(c.id, "system", reason=f"Day {d.day_number} dose not recorded by 9 pm → marked MISSED")
                await messaging.send("family", "missed_ask", case=c, day=d.day_number)
            elif now >= morning and not d.morning_sent:
                d.morning_sent = d.eve_sent = changed = True
                await messaging.send("family", "reminder_morning", case=c, day=d.day_number, place=place)
            elif eve <= now < morning and not d.eve_sent:
                d.eve_sent = changed = True
                await messaging.send("family", "reminder_eve", case=c, day=d.day_number, place=place,
                                     date=fmt_date(d.due_at))
        elif d.status == "missed" and d.missed_asked_at and not d.no_reply_escalated \
                and now - d.missed_asked_at >= timedelta(hours=24):
            with get_session() as s:
                replied = s.exec(select(Message).where(Message.case_id == c.id, Message.direction == "in",
                                                       Message.party == "family",
                                                       Message.created_at >= d.missed_asked_at)).first()
            if not replied:
                d.no_reply_escalated = changed = True
                await do_escalate(c, "no_reply", f"No reply 24h after missed Day {d.day_number} dose. "
                                  "Call the family or send a Lady Health Worker.")
        if changed:
            save(d)
            bus.publish({"type": "case", "case_id": c.id})


async def ticker_forever() -> None:
    while True:
        try:
            await tick()
        except Exception:
            log.exception("tick failed")
        await asyncio.sleep(3)
