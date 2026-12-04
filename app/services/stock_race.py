"""Facility side of the stock race: record YES/NO replies, pick the first YES, detect failed rounds."""
from sqlmodel import select

from ..agent import orchestrator as agent
from ..agent.tools import load_case, save
from ..agent.trace import log_event
from ..channels import messaging
from ..core import clock
from ..core import events as bus
from ..core.database import get_session
from ..models import SEARCHING, STOCK_CONFIRMED, Case, Facility, StockRace, StockReply
from .intake import spawn


async def stock_reply(race_id: int, facility_id: int, answer: str, *, channel: str = "sim", wait: bool = False) -> dict:
    yes = answer in ("yes", "yesrig")
    with get_session() as s:
        race = s.get(StockRace, race_id)
        fac = s.get(Facility, facility_id)
        if not race or not fac or str(facility_id) not in race.facility_ids.split(","):
            return {"error": "unknown race/facility"}
        if s.exec(select(StockReply).where(StockReply.race_id == race_id, StockReply.facility_id == facility_id)).first():
            return {"note": "already answered"}
        s.add(StockReply(race_id=race_id, case_id=race.case_id, facility_id=facility_id, answer="yes" if yes else "no",
                         rig_available=True if answer == "yesrig" else None))
        s.commit()
        case = s.get(Case, race.case_id)
    messaging.record_inbound("facility", f"{fac.code}: {'✅ ARV available' + (' + RIG' if answer == 'yesrig' else '') if yes else '❌ not available'}",
                             case_id=case.id, facility_id=fac.id, channel=channel)
    log_event(case.id, "human", actor="human", reason=f"Facility {fac.code} answered {'YES' if yes else 'NO'}"
              f"{' (+RIG)' if answer == 'yesrig' else ''} in race #{race.round}")
    await messaging.send("facility", "facility_thanks", facility=fac, code=case.code)
    bus.publish({"type": "race", "case_id": case.id, "race_id": race_id})

    trigger = None
    with get_session() as s:
        race = s.get(StockRace, race_id)
        asked = [int(x) for x in race.facility_ids.split(",") if x]
        replies = s.exec(select(StockReply).where(StockReply.race_id == race_id)).all()
        late_win = (race.status == "failed" and case.status == SEARCHING and
                    not s.exec(select(StockRace).where(StockRace.case_id == case.id, StockRace.status == "open")).first())
        if yes and (race.status == "open" or late_win):
            race.status, race.winner_facility_id = "won", facility_id
            s.add(race)
            s.commit()
            trigger = {"type": "stock_confirmed", "facility_id": facility_id, "facility_code": fac.code,
                       "rig_available": answer == "yesrig"}
            others = [i for i in asked if i != facility_id and i not in {r.facility_id for r in replies}]
        elif not yes and race.status == "open" and len(replies) == len(asked) and all(r.answer == "no" for r in replies):
            race.status, race.fail_reason = "failed", "all facilities said NO"
            s.add(race)
            s.commit()
            trigger = {"type": "stock_race_failed", "why": "all facilities said NO"}
    if trigger and trigger["type"] == "stock_confirmed":
        c = load_case(case.id)
        c.stock_confirmed_at = clock.now()
        if c.status == SEARCHING:
            c.status = STOCK_CONFIRMED
        save(c)
        with get_session() as s:
            for oid in others:
                await messaging.send("facility", "facility_not_needed", facility=s.get(Facility, oid), code=case.code)
    if trigger:
        if wait:
            await agent.run_turn(case.id, trigger)
        else:
            spawn(agent.run_turn(case.id, trigger))
    return {"ok": True, "trigger": trigger["type"] if trigger else None}
