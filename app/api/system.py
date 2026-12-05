"""Dashboard support: live event stream, metrics, facilities/stock map, safety self-test, Time Machine, demo reset."""
import asyncio
import statistics
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlmodel import SQLModel, select

from ..agent import llm
from ..agent.tools import REGIMENS
from ..content.samples import seed_samples
from ..content.seed import DEMO_BITE_LOCATION, PAKISTAN_CENTER, seed_facilities
from ..core import clock, events
from ..core.config import settings
from ..core.database import engine, get_session, init_db
from ..models import COMPLETED, COURSE_ACTIVE, Case, Dose, Escalation, Facility, StockReply
from ..safety.selftest import run_checks
from ..services import scheduler
from .deps import require_admin, require_staff

router = APIRouter(prefix="/api", dependencies=[Depends(require_staff)])


@router.get("/status")
def status():
    return {
        "demo_mode": settings.DEMO_MODE, "now": clock.now(), "clock_offset_hours": clock.offset_hours(),
        "llm": {"enabled": settings.LLM_ENABLED, "last_model_used": llm.last_good,
                "chain": [f"{a['provider']}/{a['model']}" for a in settings.llm_chain]},
        "whatsapp": {"enabled": settings.whatsapp_enabled},
        "voice_notes": bool(settings.GROQ_API_KEY), "stock_timeout_sec": settings.STOCK_REPLY_TIMEOUT_SEC,
        "demo_bite_location": DEMO_BITE_LOCATION, "pakistan_center": PAKISTAN_CENTER, "regimens": list(REGIMENS.values()),
    }


@router.get("/facilities")
def facilities():
    now = clock.now()
    with get_session() as s:
        facs = s.exec(select(Facility)).all()
        replies = s.exec(select(StockReply).where(StockReply.replied_at >= now - timedelta(days=7))
                         .order_by(StockReply.replied_at)).all()
    latest = {r.facility_id: r for r in replies if r.replied_at >= now - timedelta(hours=24)}
    week: dict[int, list] = {}
    for r in replies:
        week.setdefault(r.facility_id, []).append(r.answer)
    return [{"id": f.id, "code": f.code, "name": f.name, "type": f.type, "lat": f.lat, "lng": f.lng,
             "open_now": f.open_hour <= now.hour < f.close_hour, "hours": f"{f.open_hour}:00–{f.close_hour}:00",
             "offers_rig": f.offers_rig, "is_referral": f.is_referral, "phone_linked": bool(f.focal_chat_id), "linked_channel": f.focal_channel,
             "last_answer": latest[f.id].answer if f.id in latest else None,
             "yes_7d": week.get(f.id, []).count("yes"), "no_7d": week.get(f.id, []).count("no")} for f in facs]


@router.get("/metrics")
def metrics():
    with get_session() as s:
        cases = s.exec(select(Case).where(Case.chat_id.notlike("eval-%"))).all()  # evaluation runs excluded
        ids = {c.id for c in cases}
        doses = [d for d in s.exec(select(Dose)).all() if d.case_id in ids]
        escs = [e for e in s.exec(select(Escalation)).all() if e.case_id in ids]
    mins = [(c.stock_confirmed_at - c.created_at).total_seconds() / 60 for c in cases if c.stock_confirmed_at]
    courses = [c for c in cases if c.status in (COURSE_ACTIVE, COMPLETED)]
    reasons: dict[str, int] = {}
    for d in doses:
        if d.missed_reason:
            reasons[d.missed_reason] = reasons.get(d.missed_reason, 0) + 1
    return {
        "cases": len(cases), "courses_started": len(courses),
        "courses_completed": sum(1 for c in cases if c.status == COMPLETED),
        "median_minutes_to_confirmed_stock": round(statistics.median(mins), 1) if mins else None,
        "doses_given": sum(1 for d in doses if d.status == "given"), "doses_total": len(doses),
        "doses_missed": sum(1 for d in doses if d.status == "missed"),
        "active_cases": sum(1 for c in cases if c.status not in (COMPLETED, "CLOSED")),
        "open_escalations": sum(1 for e in escs if e.status == "open"), "missed_reasons": reasons,
    }


@router.get("/safety")
def safety():
    results = run_checks()
    return {"passed": sum(r["passed"] for r in results), "total": len(results), "checks": results}


@router.get("/stream")
async def stream():
    q = events.subscribe()

    async def gen():
        try:
            yield "retry: 2000\n\n"
            while True:
                try:
                    data = await asyncio.wait_for(q.get(), timeout=15)
                    yield f"data: {data}\n\n"
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            events.unsubscribe(q)

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


class TimeJump(BaseModel):
    hours: float = 0
    preset: str | None = None  # eve_before_next_dose | morning_of_next_dose | night_of_next_dose | reset


@router.post("/demo/time", dependencies=[Depends(require_admin)])
async def time_machine(body: TimeJump):
    if not settings.DEMO_MODE:
        raise HTTPException(403, "Time Machine is only available in demo mode")
    if body.preset == "reset":
        clock.reset()
    elif body.preset:
        with get_session() as s:
            nxt = s.exec(select(Dose).where(Dose.status == "scheduled").order_by(Dose.due_at)).first()
        if not nxt:
            raise HTTPException(400, "no scheduled dose to jump to")
        day = nxt.due_at.replace(hour=0, minute=0, second=0)
        target = {"eve_before_next_dose": day - timedelta(hours=3, minutes=59),
                  "morning_of_next_dose": day + timedelta(hours=8, minutes=1),
                  "night_of_next_dose": day + timedelta(hours=21, minutes=1)}.get(body.preset)
        if not target:
            raise HTTPException(400, "unknown preset")
        clock.jump_to(target)
    else:
        clock.advance(hours=body.hours)
    events.publish({"type": "clock", "now": clock.now()})
    await scheduler.tick()
    return {"now": clock.now(), "offset_hours": clock.offset_hours()}


@router.post("/demo/reset", dependencies=[Depends(require_admin)])
def demo_reset():
    if not settings.DEMO_MODE:
        raise HTTPException(403, "only in demo mode")
    with get_session() as s:  # keep phone links (WhatsApp / web chat) across resets
        links = {f.code: (f.focal_channel, f.focal_chat_id) for f in s.exec(select(Facility)).all() if f.focal_chat_id}
    SQLModel.metadata.drop_all(engine)
    init_db()
    seed_facilities()
    seed_samples()
    with get_session() as s:
        for f in s.exec(select(Facility)).all():
            if f.code in links:
                f.focal_channel, f.focal_chat_id = links[f.code]
                s.add(f)
        s.commit()
    clock.reset()
    events.publish({"type": "reset"})
    return {"ok": True}
