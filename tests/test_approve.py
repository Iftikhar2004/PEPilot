"""Clinician approval from a phone: signed per-case link."""
from fastapi.testclient import TestClient
from sqlmodel import select

from pepilot.agent import orchestrator
from pepilot.core.database import get_session
from pepilot.core.security import approval_path
from pepilot.main import app
from pepilot.models import AWAITING_CLINICIAN, Case, ClinicianDecision
from tests.fake_llm import FakeLLM


def test_phone_approval(monkeypatch):
    monkeypatch.setattr(orchestrator, "chat", FakeLLM().chat)
    with TestClient(app) as client:
        with get_session() as s:
            c = Case(status=AWAITING_CLINICIAN, channel="sim", chat_id="sim-approve", patient_age=9, bite_site="hand")
            s.add(c)
            s.commit()
            s.refresh(c)
        path = approval_path(c.id)
        assert client.get(f"/approve/{c.id}/wrong-token").status_code == 403
        assert client.get(f"/api/approve/{c.id}/wrong-token").status_code == 403
        assert client.get(path).status_code == 200
        summary = client.get("/api" + path).json()
        assert summary["code"] == c.code and summary["decision"] is None
        body = {"category": "III", "rig_given": True, "regimen_id": "who_id_1wk", "dose1_given": True}
        assert client.post("/api" + path, json=body).status_code == 200
        with get_session() as s:
            d = s.exec(select(ClinicianDecision).where(ClinicianDecision.case_id == c.id)).first()
        assert d and d.decided_by == "clinician (phone link)"
        assert client.post("/api" + path, json=body).status_code == 400  # cannot decide twice
