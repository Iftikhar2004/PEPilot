"""Dashboard simulator: play the family's phone and the facilities' phones in the browser.
Lets the full loop run (and be judged) even with no Telegram phones, and is clearly labelled as simulated."""
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..services import intake, stock_race
from .deps import require_staff

router = APIRouter(prefix="/api/sim", dependencies=[Depends(require_staff)])


class FamilyMsg(BaseModel):
    case_id: int | None = None
    text: str | None = None
    lat: float | None = None
    lng: float | None = None


@router.post("/family")
async def sim_family(body: FamilyMsg):
    if not body.text and body.lat is None:
        raise HTTPException(400, "send text or a location")
    chat_id = f"sim-{uuid.uuid4().hex[:8]}" if body.case_id is None else ""
    c = await intake.family_message("sim", chat_id, text=body.text, lat=body.lat, lng=body.lng, case_id=body.case_id)
    return {"case_id": c.id, "code": c.code}


class FacilityReply(BaseModel):
    race_id: int
    facility_id: int
    answer: str  # yes | no | yesrig


@router.post("/facility")
async def sim_facility(body: FacilityReply):
    if body.answer not in ("yes", "no", "yesrig"):
        raise HTTPException(400, "answer must be yes, no or yesrig")
    return await stock_race.stock_reply(body.race_id, body.facility_id, body.answer, channel="sim")
