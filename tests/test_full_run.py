"""One full case end to end, as in the reference scenario.
The LLM is replaced by a scripted test double (tests/fake_llm.py); everything else is the real code path."""
import asyncio

from sqlmodel import select

from pepilot.agent import orchestrator
from pepilot.agent.tools import execute
from pepilot.channels import messaging
from pepilot.content.seed import seed_facilities
from pepilot.core import clock
from pepilot.core.database import get_session, init_db
from pepilot.models import (AWAITING_CLINICIAN, COURSE_ACTIVE, ESCALATED, SEARCHING, AgentEvent, Case, Dose, Escalation,
                        Message, StockRace)
from pepilot.services import care, intake, scheduler, stock_race
from tests.fake_llm import FakeLLM, call, last_tool_result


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


async def scenario(llm: FakeLLM):
    init_db()
    seed_facilities()
    clock.set_time(clock.now().replace(hour=19, minute=0))  # reference scenario: bitten at 7 pm

    # 1. Roman Urdu report -> safety guard sends first aid instantly; the AI records facts, asks what's missing,
    #    and starts a parallel stock race without waiting for the rest.
    llm.then(lambda m: [call("record_report", location_text="Shikarpur", patient_age=8, bite_site="leg", bleeding=True,
                             animal_status="stray_unknown"), call("ask_missing", fields=["bite_time"])])
    llm.then(lambda m: [call("find_facilities", radius_km=25)])
    llm.then(lambda m: [call("start_stock_race",
                             facility_ids=[c["facility_id"] for c in last_tool_result(m)["candidates"][:3]])])
    llm.then(lambda m: [call("wait")])
    c = await intake.family_message("sim", "sim-test", wait=True,
                                    text="Shikarpur. Mere 8 saal ke bete ko awara kutte ne taang pe kaata, khoon nikal raha hai")
    case = get(Case, id=c.id)[0]
    assert case.status == SEARCHING and case.patient_age == 8 and case.bite_site == "leg"
    assert family_templates(c.id)[:2] == ["first_aid", "ask_bite_time"]
    race = get(StockRace, case_id=c.id)[0]
    asked = [int(x) for x in race.facility_ids.split(",")]
    assert len(asked) == 3

    # the state machine blocks unsafe moves whoever asks for them
    assert "BLOCKED" in (await execute(c.id, "schedule_doses", {"reason": "t"}, actor="test"))["error"]
    assert "BLOCKED" in (await execute(c.id, "book_visit", {"facility_id": asked[0], "reason": "t"}, actor="test"))["error"]

    # 2. facility 1 says NO, facility 2 says YES -> the AI books it and asks the clinician
    await stock_race.stock_reply(race.id, asked[0], "no", wait=True)
    llm.then(lambda m: [call("book_visit", facility_id=asked[1]), call("request_clinician_decision")])
    llm.then(lambda m: [])
    await stock_race.stock_reply(race.id, asked[1], "yes", wait=True)
    case = get(Case, id=c.id)[0]
    assert case.status == AWAITING_CLINICIAN and case.assigned_facility_id == asked[1]
    assert "booked" in family_templates(c.id)

    # 3. clinician decides -> the AI schedules the course
    llm.then(lambda m: [call("schedule_doses")])
    llm.then(lambda m: [])
    assert await care.clinician_decision(c.id, "III", True, "who_id_1wk", True, wait=True) == {"ok": True}
    assert get(Case, id=c.id)[0].status == COURSE_ACTIVE
    doses = get(Dose, case_id=c.id)
    assert [d.day_number for d in doses] == [0, 3, 7] and doses[0].status == "given"

    # 4. Time Machine: night of Day 3, dose not recorded -> missed + "what stopped you?"
    clock.jump_to(doses[1].due_at.replace(hour=21, minute=5))
    # background ticker and Time Machine can tick at the same moment: the family must still be asked only once.
    # Real sends (WhatsApp / web) yield to the event loop; make the offline send yield too so the overlap happens.
    real_send = messaging.send

    async def slow_send(*a, **kw):
        await asyncio.sleep(0.01)
        return await real_send(*a, **kw)
    messaging.send = slow_send
    try:
        await asyncio.gather(scheduler.tick(), scheduler.tick())
    finally:
        messaging.send = real_send
    assert get(Dose, case_id=c.id, day_number=3)[0].status == "missed"
    assert family_templates(c.id).count("missed_ask") == 1

    # 5. "no money for the rickshaw" -> the AI classifies and re-books. The AI does NOT call escalate here (as real
    #    models sometimes skip it): the code must still alert a human, exactly once.
    llm.then(lambda m: [call("record_reply_reason", category="money", summary="no money for rickshaw"),
                        call("reschedule_dose", day_number=3)])
    llm.then(lambda m: [])
    await intake.family_message("sim", "sim-test", text="rickshaw ke paise nahi the", wait=True)
    d3 = get(Dose, case_id=c.id, day_number=3)[0]
    assert d3.status == "scheduled" and d3.missed_reason == "money"
    assert [e.reason_code for e in get(Escalation, case_id=c.id)].count("money") == 1
    # ...and if the AI escalates anyway, no duplicate alert is created
    await execute(c.id, "escalate", {"reason_code": "money", "suggested_action": "fare", "reason": "t"}, actor="test")
    assert [e.reason_code for e in get(Escalation, case_id=c.id)].count("money") == 1

    # 6. medical question: answered by NO ONE but a clinician (guard runs before the AI; AI is not called)
    before = llm.calls
    await intake.family_message("sim", "sim-test", text="kya bukhar normal hai?", wait=True)
    assert family_templates(c.id)[-1] == "medical_forward" and llm.calls == before

    # 7. danger sign -> emergency template + blocking escalation, AI skipped
    await intake.family_message("sim", "sim-test", text="bachay ko pani se dar lag raha hai", wait=True)
    assert family_templates(c.id)[-1] == "danger" and get(Case, id=c.id)[0].status == ESCALATED
    assert llm.calls == before

    # 8. every AI model down -> a human gets the step (no guessing)
    async def down(messages, tools):
        raise orchestrator.LLMUnavailable("rate limited")
    orchestrator.chat = down
    c2 = await intake.family_message("sim", "sim-test-2", text="Larkana mein kutte ne kaata", wait=True)
    # a known town in the text is enough: the system starts the search itself, and a person is still alerted
    assert family_templates(c2.id) == ["first_aid", "searching"]
    assert get(Case, id=c2.id)[0].status == SEARCHING
    assert any(e.reason_code == "llm_unavailable" for e in get(Escalation, case_id=c2.id))
    # no place it can recognise: first aid + a person takes over (no guessing)
    c2b = await intake.family_message("sim", "sim-test-2b", text="mere bete ko kutte ne kaata", wait=True)
    assert family_templates(c2b.id) == ["first_aid", "help_coming"]

    # 9. every AI model down but the family shared a location pin -> the code still starts the vaccine search
    c3 = await intake.family_message("sim", "sim-test-3", lat=27.955, lng=68.638, wait=True)
    races = get(StockRace, case_id=c3.id)
    assert len(races) == 1 and races[0].facility_ids, "fallback search did not start"
    assert get(Case, id=c3.id)[0].status == SEARCHING
    assert any(e.reason_code == "llm_unavailable" for e in get(Escalation, case_id=c3.id))
    # ...and the fixed next steps still happen: hospital says yes -> booked; clinician decides -> doses scheduled
    fid = int(races[0].facility_ids.split(",")[0])
    await stock_race.stock_reply(races[0].id, fid, "yes", wait=True)
    assert get(Case, id=c3.id)[0].status == AWAITING_CLINICIAN and "booked" in family_templates(c3.id)
    assert await care.clinician_decision(c3.id, "III", True, "who_id_1wk", True, wait=True) == {"ok": True}
    assert get(Case, id=c3.id)[0].status == COURSE_ACTIVE and len(get(Dose, case_id=c3.id)) == 3

    # 10. the AI books the visit, then fails mid-step: the fallback finishes the step without repeating the booking
    c4 = await intake.family_message("sim", "sim-test-4", lat=27.955, lng=68.638, wait=True)
    race4 = get(StockRace, case_id=c4.id)[0]
    fid4 = int(race4.facility_ids.split(",")[0])
    calls = {"n": 0}

    async def book_then_fail(messages, tools):
        calls["n"] += 1
        if calls["n"] == 1:
            return await FakeLLM().then(lambda m: [call("book_visit", facility_id=fid4)]).chat(messages, tools)
        raise orchestrator.LLMUnavailable("rate limited")
    orchestrator.chat = book_then_fail
    await stock_race.stock_reply(race4.id, fid4, "yes", wait=True)
    assert get(Case, id=c4.id)[0].status == AWAITING_CLINICIAN
    blocked = [e for e in get(AgentEvent, case_id=c4.id) if e.kind == "guard" and "blocked" in (e.reason or "")]
    assert not blocked, [e.reason for e in blocked]
    clock.reset()


def test_full_run(monkeypatch):
    llm = FakeLLM()
    monkeypatch.setattr(orchestrator, "chat", llm.chat)
    asyncio.run(scenario(llm))
