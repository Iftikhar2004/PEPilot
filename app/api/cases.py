"""Staff endpoints: cases, Agent Brain trace, clinician approval, dose tracking, escalations, run-log export."""
import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse, Response
from pydantic import BaseModel
from sqlmodel import select

from ..core.database import get_session
from ..models import Case, Escalation
from ..services import care
from .deps import require_staff
from .serializers import case_detail, case_row, events_for, run_log_markdown

router = APIRouter(prefix="/api", dependencies=[Depends(require_staff)])


@router.get("/cases")
def list_cases():
    with get_session() as s:
        rows = s.exec(select(Case).where(Case.chat_id.notlike("eval-%")).order_by(Case.id.desc())).all()
    return [case_row(c) for c in rows]


@router.get("/cases/{case_id}")
def get_case(case_id: int):
    d = case_detail(case_id)
    if not d:
        raise HTTPException(404, "case not found")
    return d


@router.get("/cases/{case_id}/events")
def get_events(case_id: int):
    return events_for(case_id)


@router.get("/cases/{case_id}/runlog.md", response_class=PlainTextResponse)
def runlog_md(case_id: int):
    md = run_log_markdown(case_id)
    return PlainTextResponse(md, headers={"Content-Disposition": f'attachment; filename="pepilot-run-{case_id}.md"'})


@router.get("/cases/{case_id}/runlog.json")
def runlog_json(case_id: int):
    body = json.dumps({"case": case_detail(case_id), "events": events_for(case_id),
                       "note": "Demo data: facilities, patients and stock are synthetic."},
                      ensure_ascii=False, indent=2, default=str)
    return Response(body, media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="pepilot-run-{case_id}.json"'})


class Decision(BaseModel):
    category: str
    rig_given: bool
    regimen_id: str
    dose1_given: bool
    decided_by: str = "clinician"


@router.post("/cases/{case_id}/decision")
async def post_decision(case_id: int, body: Decision):
    res = await care.clinician_decision(case_id, body.category, body.rig_given, body.regimen_id, body.dose1_given,
                                        body.decided_by)
    if "error" in res:
        raise HTTPException(400, res["error"])
    return res


@router.post("/doses/{dose_id}/given")
async def post_dose_given(dose_id: int):
    res = await care.mark_dose_given(dose_id)
    if "error" in res:
        raise HTTPException(400, res["error"])
    return res


@router.get("/escalations")
def list_escalations():
    with get_session() as s:
        rows = s.exec(select(Escalation, Case).where(Escalation.case_id == Case.id, Case.chat_id.notlike("eval-%"))
                      .order_by(Escalation.id.desc())).all()
    return [{"id": e.id, "case_id": c.id, "case_code": c.code, "reason_code": e.reason_code,
             "suggested_action": e.suggested_action, "status": e.status, "created_at": e.created_at} for e, c in rows]


@router.post("/escalations/{esc_id}/resolve")
def post_resolve(esc_id: int):
    res = care.resolve_escalation(esc_id)
    if "error" in res:
        raise HTTPException(404, res["error"])
    return res
