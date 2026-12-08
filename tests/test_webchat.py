"""Public web chat (testers + backup channel): any phone browser, no number limit, each chat sees only itself."""
import time

from fastapi.testclient import TestClient
from sqlmodel import select

from pepilot.agent import orchestrator
from pepilot.core.database import get_session
from pepilot.main import app
from pepilot.models import Facility, StockRace
from tests.fake_llm import FakeLLM, call

FAMILY = "web-" + "a1" * 16
HOSPITAL = "web-" + "b2" * 16


def wait_for(client, chat, predicate, timeout=3.0):
    end = time.time() + timeout
    while time.time() < end:
        msgs = client.get(f"/api/chat/{chat}/messages").json()
        if predicate(msgs):
            return msgs
        time.sleep(0.05)
    raise AssertionError(f"timed out; last messages: {[m['text'][:40] for m in msgs]}")


def test_web_chat_family_and_hospital(monkeypatch):
    llm = FakeLLM()
    monkeypatch.setattr(orchestrator, "chat", llm.chat)
    with TestClient(app) as client:
        assert client.get("/chat").status_code == 200
        assert client.post("/api/chat/not-a-valid-id/message", json={"text": "hi"}).status_code == 400

        # a tester's phone becomes hospital D (open 24h)
        assert client.post(f"/api/chat/{HOSPITAL}/message", json={"text": "facility D"}).status_code == 200
        wait_for(client, HOSPITAL, lambda ms: any("stock contact" in m["text"] for m in ms))
        with get_session() as s:
            d = s.exec(select(Facility).where(Facility.code == "D")).first()
        assert d.focal_channel == "web" and d.focal_chat_id == HOSPITAL

        # a family reports a bite; first aid arrives instantly; the AI asks hospital D
        llm.then(lambda m: [call("record_report", location_text="Shikarpur", patient_age=9)])
        llm.then(lambda m: [call("start_stock_race", facility_ids=[d.id])])
        llm.then(lambda m: [])
        client.post(f"/api/chat/{FAMILY}/message", json={"text": "Shikarpur, 9 saal ke bachay ko kutte ne kaata"})
        fam = wait_for(client, FAMILY, lambda ms: any((m["template_id"] or "").startswith("first_aid") for m in ms))
        assert fam[0]["direction"] == "in"  # the family's own message is shown in their chat

        hosp = wait_for(client, HOSPITAL, lambda ms: any(m["buttons"] for m in ms))
        stock = next(m for m in hosp if m["buttons"])
        yes = next(b for row in stock["buttons"] for b in row if b["data"].endswith(":yes"))

        # privacy: the family's chat never contains the hospital's messages and vice versa
        assert not any(m["buttons"] for m in client.get(f"/api/chat/{FAMILY}/messages").json())
        # only the linked hospital phone can answer
        assert client.post(f"/api/chat/{FAMILY}/button", json={"data": yes["data"]}).json()["result"].startswith("Not authorised")

        llm.then(lambda m: [call("book_visit", facility_id=d.id), call("request_clinician_decision")])
        llm.then(lambda m: [])
        assert client.post(f"/api/chat/{HOSPITAL}/button", json={"data": yes["data"]}).json()["result"].startswith("Recorded")
        wait_for(client, FAMILY, lambda ms: any(m["template_id"] == "booked" for m in ms))
        with get_session() as s:
            race = s.exec(select(StockRace).where(StockRace.winner_facility_id == d.id)).first()
        assert race is not None

        client.post(f"/api/chat/{HOSPITAL}/message", json={"text": "facility off"})
