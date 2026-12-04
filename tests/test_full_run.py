"""One full case, end to end, exactly as in the demo script (PRD §13), with the rule-based planner."""
import asyncio

from sqlmodel import select

from app.agent.tools import execute
from app.core import clock
from app.core.database import get_session, init_db
from app.content.seed import seed_facilities
from app.models import (AWAITING_CLINICIAN, COURSE_ACTIVE, ESCALATED, SEARCHING, Case, Dose, Escalation, Message,
                        StockRace)
from app.services import care, intake, scheduler, stock_race


def family_templates(case_id):
    with get_session() as s:
        return [m.template_id for m in s.exec(select(Message).where(Message.case_id == case_id, Message.party == "family",
                                                                    Message.direction == "out").order_by(Message.id))]


def get(model, **where):
    with get_session() as s:
        q = select(model)
        for k, v in where.items():
            q = q.where(getattr(model, k) == v)
        return s.exec(q.order_by(model.id)).all()


async def scenario():
    init_db()
    seed_facilities()
    clock.set_time(clock.now().replace(hour=19, minute=0))  # PRD scenario: bitten at 7 pm

    # 1. report in Roman Urdu with a town name -> first aid + questions + parallel stock race, no waiting
    c = await intake.family_message("sim", "sim-test", wait=True,
                                    text="Shikarpur. Mere 8 saal ke bete ko awara kutte ne taang pe kaata, khoon nikal raha hai")
    case = get(Case, id=c.id)[0]
    assert case.status == SEARCHING
    assert case.patient_age == 8 and case.bite_site == "leg" and case.bleeding is True
    assert family_templates(c.id)[0] == "first_aid"
    race = get(StockRace, case_id=c.id)[0]
    asked = [int(x) for x in race.facility_ids.split(",")]
    assert len(asked) == 3

    # guard: cannot schedule or book before stock is confirmed / clinician decides
    blocked = await execute(c.id, "schedule_doses", {"reason": "test"}, actor="test")
    assert "BLOCKED" in blocked["error"]
    blocked = await execute(c.id, "book_visit", {"facility_id": asked[0], "reason": "test"}, actor="test")
    assert "BLOCKED" in blocked["error"]

    # 2. facility 1 says NO, facility 2 says YES -> booked, waiting for clinician
    await stock_race.stock_reply(race.id, asked[0], "no", wait=True)
    await stock_race.stock_reply(race.id, asked[1], "yes", wait=True)
    case = get(Case, id=c.id)[0]
    assert case.status == AWAITING_CLINICIAN and case.assigned_facility_id == asked[1]
    assert "booked" in family_templates(c.id)

    # 3. clinician decides -> course scheduled
    res = await care.clinician_decision(c.id, "III", True, "who_id_1wk", True, wait=True)
    assert res == {"ok": True}
    case = get(Case, id=c.id)[0]
    assert case.status == COURSE_ACTIVE
    doses = get(Dose, case_id=c.id)
    assert [d.day_number for d in doses] == [0, 3, 7] and doses[0].status == "given"

    # 4. Time Machine: night of Day 3 with no dose recorded -> missed + "what stopped you?"
    clock.jump_to(doses[1].due_at.replace(hour=21, minute=5))
    await scheduler.tick()
    assert get(Dose, case_id=c.id, day_number=3)[0].status == "missed"
    assert family_templates(c.id)[-1] == "missed_ask"

    # 5. family: no money for the rickshaw -> rebooked + human escalation with a concrete action
    await intake.family_message("sim", "sim-test", text="rickshaw ke paise nahi the", wait=True)
    d3 = get(Dose, case_id=c.id, day_number=3)[0]
    assert d3.status == "scheduled" and d3.missed_reason == "money"
    assert any(e.reason_code == "money" for e in get(Escalation, case_id=c.id))

    # 6. medical question is never answered by the agent
    await intake.family_message("sim", "sim-test", text="kya bukhar normal hai?", wait=True)
    assert family_templates(c.id)[-1] == "medical_forward"

    # 7. danger sign -> emergency template + blocking escalation
    await intake.family_message("sim", "sim-test", text="bachay ko pani se dar lag raha hai", wait=True)
    assert family_templates(c.id)[-1] == "danger"
    assert get(Case, id=c.id)[0].status == ESCALATED
    clock.reset()


def test_full_run():
    asyncio.run(scenario())
