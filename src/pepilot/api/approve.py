"""Clinician approval from a phone: a signed link opens one screen with the case summary and the decision form."""
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlmodel import select

from ..agent.tools import REGIMENS
from pathlib import Path
from ..core.database import get_session
from ..core.security import approval_path, valid_approval
from ..models import Case, ClinicianDecision, Facility
from ..services import care
from .deps import require_staff

router = APIRouter()


def _check(case_id: int, token: str) -> Case:
    if not valid_approval(case_id, token):
        raise HTTPException(403, "This approval link is not valid")
    with get_session() as s:
        c = s.get(Case, case_id)
    if not c:
        raise HTTPException(404, "case not found")
    return c


@router.get("/approve/{case_id}/{token}", include_in_schema=False)
def approve_page(case_id: int, token: str):
    _check(case_id, token)
    return FileResponse(Path(__file__).resolve().parents[1] / "web" / "approve.html")


@router.get("/api/approve/{case_id}/{token}")
def approve_summary(case_id: int, token: str):
    c = _check(case_id, token)
    with get_session() as s:
        f = s.get(Facility, c.assigned_facility_id) if c.assigned_facility_id else None
        d = s.exec(select(ClinicianDecision).where(ClinicianDecision.case_id == case_id)).first()
    return {
        "code": c.code, "status": c.status, "patient_age": c.patient_age, "bite_site": c.bite_site,
        "bleeding": c.bleeding, "bite_time": c.bite_time_text, "animal_status": c.animal_status,
        "facility": f.name if f else None, "regimens": list(REGIMENS.values()),
        "decision": {"category": d.category, "rig_given": d.rig_given, "regimen": REGIMENS[d.regimen_id]["name"]} if d else None,
    }


class Decision(BaseModel):
    category: str
    rig_given: bool
    regimen_id: str
    dose1_given: bool


@router.post("/api/approve/{case_id}/{token}")
async def approve_submit(case_id: int, token: str, body: Decision):
    _check(case_id, token)
    res = await care.clinician_decision(case_id, body.category, body.rig_given, body.regimen_id, body.dose1_given,
                                        decided_by="clinician (phone link)")
    if "error" in res:
        raise HTTPException(400, res["error"])
    return res


@router.get("/api/cases/{case_id}/approval-link", dependencies=[Depends(require_staff)])
def approval_link(case_id: int, request: Request):
    return {"url": str(request.base_url).rstrip("/") + approval_path(case_id)}
