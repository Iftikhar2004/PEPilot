"""Human-in-the-loop actions: clinician decision, doses marked given, coordinator resolving escalations."""
from sqlmodel import select

from ..agent import orchestrator as agent
from ..agent.tools import REGIMENS, load_case, set_status
from ..agent.trace import log_event
from ..channels import messaging
from ..core import clock
from ..core import events as bus
from ..core.database import get_session
from ..models import AWAITING_CLINICIAN, BOOKED, COMPLETED, ESCALATED, ClinicianDecision, Dose, Escalation
from .intake import spawn


async def clinician_decision(case_id: int, category: str, rig_given: bool, regimen_id: str, dose1_given: bool,
                             decided_by: str = "clinician", wait: bool = False) -> dict:
    c = load_case(case_id)
    if c.status not in (AWAITING_CLINICIAN, BOOKED):
        return {"error": f"case is {c.status}, not awaiting a clinician"}
    if category not in ("I", "II", "III") or regimen_id not in REGIMENS:
        return {"error": "invalid category or regimen"}
    if not dose1_given:
        return {"error": "confirm that dose 1 was given before approving the course"}
    with get_session() as s:
        if s.exec(select(ClinicianDecision).where(ClinicianDecision.case_id == case_id)).first():
            return {"error": "decision already recorded"}
        s.add(ClinicianDecision(case_id=case_id, category=category, rig_given=rig_given, regimen_id=regimen_id,
                                dose1_given=dose1_given, decided_by=decided_by[:60]))
        s.commit()
    if c.status == BOOKED:
        set_status(c, AWAITING_CLINICIAN)
    log_event(case_id, "human", actor="human", reason=f"CLINICIAN decided: Category {category}, RIG "
              f"{'given' if rig_given else 'not given'}, regimen {REGIMENS[regimen_id]['name']}, dose 1 given")
    trigger = {"type": "clinician_decided"}
    if wait:
        await agent.run_turn(case_id, trigger)
    else:
        spawn(agent.run_turn(case_id, trigger))
    return {"ok": True}


async def mark_dose_given(dose_id: int) -> dict:
    with get_session() as s:
        d = s.get(Dose, dose_id)
        if not d or d.status == "given":
            return {"error": "dose not found or already given"}
        d.status, d.given_at = "given", clock.now()
        s.add(d)
        s.commit()
        remaining = s.exec(select(Dose).where(Dose.case_id == d.case_id, Dose.status != "given")).all()
    c = load_case(d.case_id)
    log_event(c.id, "human", actor="human", reason=f"Day {d.day_number} dose marked GIVEN by facility/clinician")
    await messaging.send("family", "dose_recorded", case=c, day=d.day_number)
    if not remaining:
        await messaging.send("family", "course_complete", case=c)
        set_status(c, COMPLETED)
    bus.publish({"type": "case", "case_id": c.id})
    return {"ok": True, "course_complete": not remaining}


def resolve_escalation(esc_id: int) -> dict:
    with get_session() as s:
        e = s.get(Escalation, esc_id)
        if not e:
            return {"error": "not found"}
        e.status, e.resolved_at = "resolved", clock.now()
        s.add(e)
        s.commit()
    c = load_case(e.case_id)
    log_event(c.id, "human", actor="human", reason=f"coordinator resolved escalation '{e.reason_code}'")
    if c.status == ESCALATED and c.prev_status:
        set_status(c, c.prev_status)
    bus.publish({"type": "escalation", "case_id": c.id})
    return {"ok": True}
