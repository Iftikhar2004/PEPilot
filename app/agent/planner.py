"""Rule-based planner: drives the SAME tools (same state-machine guards) when the LLM is unavailable
(no key, rate limit, outage). Every action it takes is labelled 'fallback' in the Agent Brain trace."""
from sqlmodel import select

from ..core.database import get_session
from ..models import COURSE_ACTIVE, REPORTED, SEARCHING, TRIAGING, Dose
from ..safety import guards
from .tools import execute, load_case, missing_fields, open_race


async def fallback_turn(case_id: int, trigger: dict) -> None:
    async def run(name: str, reason: str, **args):
        return await execute(case_id, name, {**args, "reason": reason}, actor="fallback")

    t = trigger.get("type")
    c = load_case(case_id)

    if t in ("family_message", "family_location") and c.status in (REPORTED, TRIAGING, SEARCHING):
        if t == "family_message":
            facts = guards.rule_extract(trigger.get("text", ""))
            if facts or c.status == REPORTED:
                await run("record_report", "save facts found by keyword rules", **facts)
        if not load_case(case_id).first_aid_sent:
            await run("send_template", "first aid must go out immediately", template_id="first_aid")
        await _intake_next(case_id, run)
        return

    if t == "stock_confirmed":
        await run("book_visit", "first facility to confirm stock wins", facility_id=trigger["facility_id"])
        await run("request_clinician_decision", "medical decisions belong to a clinician")
        return

    if t == "stock_race_failed":
        if c.races_count >= 2:
            await run("refer_to_major_hospital", "2 rounds without stock → referral + human")
            return
        radius = 40 if c.races_count == 1 else 80
        res = await run("find_facilities", f"widen search to {radius} km", radius_km=radius)
        cands = res.get("candidates") or []
        if cands:
            await run("start_stock_race", "ask the next nearest facilities in parallel",
                      facility_ids=[x["facility_id"] for x in cands[:3]])
        else:
            await run("refer_to_major_hospital", "no more candidates nearby")
        return

    if t == "clinician_decided":
        await run("schedule_doses", "clinician approved: build the course from their regimen")
        return

    if t == "family_message" and c.status == COURSE_ACTIVE:
        with get_session() as s:
            missed = s.exec(select(Dose).where(Dose.case_id == case_id, Dose.status == "missed")
                            .order_by(Dose.day_number)).first()
        if not missed:
            await run("send_template", "no pending question; acknowledge", template_id="ack")
            return
        cat = guards.rule_classify_reply(trigger.get("text", ""))
        await run("record_reply_reason", "keyword classification of the missed-dose reply", category=cat,
                  summary=trigger.get("text", "")[:120])
        if cat in ("forgot", "fear", "other"):
            await run("reschedule_dose", "re-book for tomorrow", day_number=missed.day_number)
        elif cat in ("money", "transport"):
            await run("reschedule_dose", "re-book for tomorrow", day_number=missed.day_number)
            await run("escalate", f"{cat} barrier needs a human", reason_code=cat,
                      suggested_action=f"Family missed Day {missed.day_number} because of {cat}. Arrange transport/fare "
                                       f"support or a Lady Health Worker visit before the new date.", notify_family=True)
        elif cat == "dose_taken":
            await run("escalate", "verify before marking the dose", reason_code="verify_dose",
                      suggested_action=f"Family says Day {missed.day_number} dose was taken. Confirm with the facility.")
        else:  # child_unwell / medical_question
            await run("escalate", "health concern → clinician", reason_code="child_unwell",
                      suggested_action="Family reports the patient is unwell. Clinician to call.", notify_family=False)
            await run("send_template", "tell family a doctor will reply", template_id="medical_forward")
        return

    if t in ("family_message", "family_location"):
        await run("send_template", "nothing to act on in this state; acknowledge", template_id="ack")


async def _intake_next(case_id: int, run) -> None:
    c = load_case(case_id)
    missing = [m for m in missing_fields(c) if m not in c.asked_fields.split(",")]
    if missing:
        await run("ask_missing", "ask everything still missing in one message", fields=missing)
    c = load_case(case_id)
    if c.lat is not None and c.status in (TRIAGING, REPORTED) and not open_race(case_id) and c.races_count == 0:
        res = await run("find_facilities", "location known: search now, don't wait for other details", radius_km=25)
        cands = res.get("candidates") or []
        if cands:
            await run("start_stock_race", "ask the 3 best facilities at the same time",
                      facility_ids=[x["facility_id"] for x in cands[:3]])
        else:
            await run("refer_to_major_hospital", "no open facility within 25 km")
