"""Surveillance endpoints: overview, hotspot alert to the animal-control team, and the bite-registry export."""
import csv
import io

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from sqlmodel import select

from ..channels import messaging
from ..core.database import get_session
from ..models import Case, ClinicianDecision, Dose, Facility, SurveillanceAlert
from ..services import geo, surveillance
from .deps import require_staff

router = APIRouter(prefix="/api", dependencies=[Depends(require_staff)])


@router.get("/surveillance")
def get_surveillance():
    return surveillance.overview()


class AlertIn(BaseModel):
    lat: float
    lng: float


@router.post("/surveillance/alert")
async def alert(body: AlertIn):
    spot = next((h for h in surveillance.hotspots() if abs(h["lat"] - body.lat) < 1e-3 and abs(h["lng"] - body.lng) < 1e-3), None)
    if not spot:
        raise HTTPException(404, "hotspot not found")
    if spot["alerted_at"]:
        return {"ok": True, "note": "already alerted"}
    link = f"https://www.google.com/maps/search/?api=1&query={spot['lat']},{spot['lng']}"
    msg = await messaging.send("coordinator", "hotspot_alert", count=spot["count"], km=int(surveillance.HOTSPOT_KM),
                               district=spot["district"], days=surveillance.HOTSPOT_DAYS, lat=spot["lat"], lng=spot["lng"], link=link)
    with get_session() as s:
        s.add(SurveillanceAlert(district=spot["district"], lat=spot["lat"], lng=spot["lng"], case_count=spot["count"], message=msg.text))
        s.commit()
    return {"ok": True, "delivered_to": msg.channel}


@router.get("/export/bites.csv")
def export_bites():
    """Bite & PEP registry for the district health office (no names or phone numbers)."""
    with get_session() as s:
        cases = s.exec(select(Case).where(Case.chat_id.notlike("eval-%")).order_by(Case.id)).all()
        facs = {f.id: f for f in s.exec(select(Facility)).all()}
        decisions = {d.case_id: d for d in s.exec(select(ClinicianDecision)).all()}
        doses = s.exec(select(Dose)).all()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["case", "reported_at", "district", "province", "age", "bite_site", "bleeding", "animal", "status",
                "hospital", "minutes_to_confirmed_vaccine", "who_category", "rig_given", "doses_given", "doses_total", "sample"])
    for c in cases:
        district, province = geo.nearest_district(c.lat, c.lng) if c.lat is not None else ("", "")
        d = decisions.get(c.id)
        mine = [x for x in doses if x.case_id == c.id]
        mins = round((c.stock_confirmed_at - c.created_at).total_seconds() / 60, 1) if c.stock_confirmed_at else ""
        w.writerow([c.code, c.created_at.isoformat(timespec="minutes"), district, province, c.patient_age, c.bite_site,
                    c.bleeding, c.animal_status, c.status, facs[c.assigned_facility_id].name if c.assigned_facility_id in facs else "",
                    mins, d.category if d else "", d.rig_given if d else "", sum(x.status == "given" for x in mine), len(mine),
                    c.chat_id.startswith("sample-")])
    return Response(buf.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="pepilot-bite-registry.csv"'})
