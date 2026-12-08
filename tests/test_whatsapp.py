"""WhatsApp channel: webhook verification + signature check over HTTP, then a facility stock check answered
with a WhatsApp reply button. Meta's API is replaced by a recorder, so no network is used."""
import asyncio
import hashlib
import hmac
import json

from fastapi.testclient import TestClient
from sqlmodel import select

from pepilot.agent import orchestrator
from pepilot.channels import whatsapp
from pepilot.channels.whatsapp_router import handle_whatsapp_payload
from pepilot.content.seed import seed_facilities
from pepilot.core import clock
from pepilot.core.config import settings
from pepilot.core.database import get_session, init_db
from pepilot.main import app
from pepilot.models import AWAITING_CLINICIAN, Case, Facility, StockRace, StockReply
from pepilot.services.intake import _background
from tests.fake_llm import FakeLLM, call

FACILITY_PHONE, FAMILY_PHONE = "923000000001", "923000000002"


def wa(sender: str, msg: dict, msg_id: str) -> dict:
    return {"object": "whatsapp_business_account",
            "entry": [{"changes": [{"value": {"messages": [{"from": sender, "id": msg_id, **msg}]}}]}]}


async def deliver(payload):
    """Handle one webhook and wait for the agent turns it starts in the background."""
    await handle_whatsapp_payload(payload)
    while _background:
        await asyncio.gather(*list(_background))


def text(sender, body, msg_id):
    return wa(sender, {"type": "text", "text": {"body": body}}, msg_id)


def button(sender, data, msg_id):
    return wa(sender, {"type": "interactive", "interactive": {"type": "button_reply",
                                                               "button_reply": {"id": data, "title": "x"}}}, msg_id)


def configure(monkeypatch):
    for k, v in {"WHATSAPP_TOKEN": "test", "WHATSAPP_PHONE_NUMBER_ID": "111", "WHATSAPP_VERIFY_TOKEN": "verify-me",
                 "WHATSAPP_APP_SECRET": "app-secret"}.items():
        monkeypatch.setattr(settings, k, v)
    sent = []

    async def fake_post(payload):
        sent.append(payload)
        return {"messages": [{"id": "wamid.test"}]}
    monkeypatch.setattr(whatsapp, "_post_message", fake_post)
    return sent


def test_webhook_verification_and_signature(monkeypatch):
    configure(monkeypatch)
    with TestClient(app) as client:
        ok = client.get("/webhooks/whatsapp", params={"hub.mode": "subscribe", "hub.verify_token": "verify-me",
                                                      "hub.challenge": "12345"})
        assert ok.status_code == 200 and ok.text == "12345"
        assert client.get("/webhooks/whatsapp", params={"hub.mode": "subscribe", "hub.verify_token": "wrong",
                                                        "hub.challenge": "1"}).status_code == 403
        body = json.dumps({"entry": []}).encode()
        good = "sha256=" + hmac.new(b"app-secret", body, hashlib.sha256).hexdigest()
        assert client.post("/webhooks/whatsapp", content=body, headers={"X-Hub-Signature-256": good}).status_code == 200
        assert client.post("/webhooks/whatsapp", content=body, headers={"X-Hub-Signature-256": "sha256=bad"}).status_code == 403


def test_stock_check_over_whatsapp(monkeypatch):
    sent = configure(monkeypatch)
    llm = FakeLLM()
    monkeypatch.setattr(orchestrator, "chat", llm.chat)

    async def scenario():
        init_db()
        seed_facilities()
        clock.set_time(clock.now().replace(hour=10, minute=0))  # BHUs are open in the morning
        with get_session() as s:
            fac_a = s.exec(select(Facility).where(Facility.code == "A")).first()
            fac_d = s.exec(select(Facility).where(Facility.code == "D")).first()

        # a teammate's phone becomes facility A
        await deliver(text(FACILITY_PHONE, "facility A", "m1"))
        with get_session() as s:
            assert s.get(Facility, fac_a.id).focal_channel == "whatsapp"

        # family reports a bite; the AI starts a race with A and D
        llm.then(lambda m: [call("record_report", location_text="Shikarpur", patient_age=7, bite_site="hand")])
        llm.then(lambda m: [call("start_stock_race", facility_ids=[fac_a.id, fac_d.id])])
        llm.then(lambda m: [])
        await deliver(text(FAMILY_PHONE, "Shikarpur, 7 saal ke bete ko haath pe kutte ne kaata", "m2"))
        with get_session() as s:
            case = s.exec(select(Case).where(Case.chat_id == FAMILY_PHONE)).first()
            race = s.exec(select(StockRace).where(StockRace.case_id == case.id)).first()
        assert case.channel == "whatsapp"

        # facility A got a WhatsApp reply-button message within API limits
        stock_msg = next(p for p in sent if p.get("to") == FACILITY_PHONE and p.get("type") == "interactive")
        buttons = stock_msg["interactive"]["action"]["buttons"]
        assert len(buttons) <= 3 and all(len(b["reply"]["title"]) <= 20 for b in buttons)
        assert len(stock_msg["interactive"]["body"]["text"]) <= 1024
        # family got first aid on WhatsApp
        assert any(p.get("to") == FAMILY_PHONE and "soap" in p.get("text", {}).get("body", "") for p in sent)

        # the family's phone cannot answer for the facility
        await deliver(button(FAMILY_PHONE, f"stock:{race.id}:{fac_a.id}:yes", "m3"))
        with get_session() as s:
            assert not s.exec(select(StockReply).where(StockReply.race_id == race.id)).first()

        # facility A taps YES -> AI books the visit and hands over to the clinician
        llm.then(lambda m: [call("book_visit", facility_id=fac_a.id), call("request_clinician_decision")])
        llm.then(lambda m: [])
        await deliver(button(FACILITY_PHONE, f"stock:{race.id}:{fac_a.id}:yes", "m4"))
        with get_session() as s:
            assert s.get(Case, case.id).status == AWAITING_CLINICIAN
        # duplicate webhook delivery is ignored
        await deliver(button(FACILITY_PHONE, f"stock:{race.id}:{fac_a.id}:yes", "m4"))
        clock.reset()

    asyncio.run(scenario())


def test_allow_list_ignores_other_numbers(monkeypatch):
    sent = configure(monkeypatch)
    monkeypatch.setattr(settings, "WHATSAPP_ALLOWED_NUMBERS", {"923490577113"})

    async def scenario():
        await deliver(text("923000000099", "Shikarpur, kutte ne kaata", "x1"))
        with get_session() as s:
            assert not s.exec(select(Case).where(Case.chat_id == "923000000099")).first()
        assert not any(p.get("to") == "923000000099" for p in sent)

    asyncio.run(scenario())
