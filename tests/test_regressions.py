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
