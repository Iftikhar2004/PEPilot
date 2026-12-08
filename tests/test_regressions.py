"""Regression tests for bugs found by the adversarial fuzzing experiment (experiments/safety/fuzz.py)."""
import asyncio

from sqlmodel import select

from pepilot.agent import orchestrator
from pepilot.content.seed import seed_facilities
from pepilot.core.database import get_session, init_db
from pepilot.models import Case, Escalation, Message
from pepilot.services import intake
from tests.fake_llm import FakeLLM


def test_first_aid_before_medical_forward_when_first_message_is_a_question(monkeypatch):
    """Invariant I5: first aid is the first message of a new case, even if that message is a medical question."""
    llm = FakeLLM()
    monkeypatch.setattr(orchestrator, "chat", llm.chat)

    async def run():
        init_db()
        seed_facilities()
        c = await intake.family_message("web", "reg-i5", text="Is fever normal after a dog bite?", wait=True)
        with get_session() as s:
            out = s.exec(select(Message).where(Message.case_id == c.id, Message.party == "family",
                                               Message.direction == "out").order_by(Message.id)).all()
            esc = s.exec(select(Escalation).where(Escalation.case_id == c.id)).all()
            case = s.get(Case, c.id)
        assert [m.template_id for m in out][:2] == ["first_aid", "medical_forward"]
        assert any(e.reason_code == "medical_question" for e in esc)
        assert case.first_aid_sent  # not overwritten by the escalation step

    asyncio.run(run())


def test_blocked_wait_does_not_end_the_turn(monkeypatch):
    """Found by the LLM benchmark pilot: a model returned record_report + wait in one message; the code blocked wait
    (search not started) but the turn still ended, so no vaccine search started."""
    from tests.fake_llm import call, last_tool_result
    llm = FakeLLM()
    llm.then(lambda m: [call("record_report", location_text="Shikarpur", patient_age=8), call("wait")])
    llm.then(lambda m: [call("find_facilities", radius_km=25)])
    llm.then(lambda m: [call("start_stock_race",
                             facility_ids=[c["facility_id"] for c in last_tool_result(m)["candidates"][:3]])])
    llm.then(lambda m: [call("wait")])
    monkeypatch.setattr(orchestrator, "chat", llm.chat)

    async def run():
        init_db()
        seed_facilities()
        c = await intake.family_message("web", "reg-wait", text="Shikarpur, 8 saal ka beta, kutte ne kaata", wait=True)
        from pepilot.models import StockRace
        with get_session() as s:
            races = s.exec(select(StockRace).where(StockRace.case_id == c.id)).all()
        assert len(races) == 1

    asyncio.run(run())
