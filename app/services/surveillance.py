"""One Health surveillance: where bites happen, where vaccine runs out, and bite hotspots for animal control.
Human bite data is rarely linked to dog-vaccination work; this closes that gap with data PEPilot already has."""
from datetime import timedelta

from sqlmodel import select

from ..core import clock
from ..core.database import get_session
from ..models import Case, Facility, StockReply, SurveillanceAlert
from . import geo

HOTSPOT_KM = 3.0
HOTSPOT_DAYS = 14
HOTSPOT_MIN = 3


def _cases(days: int) -> list[Case]:
    since = clock.now() - timedelta(days=days)
    with get_session() as s:
        return [c for c in s.exec(select(Case).where(Case.created_at >= since, Case.chat_id.notlike("eval-%"))).all()
                if c.lat is not None]


def hotspots() -> list[dict]:
    """Greedy clustering: groups of >= 3 bites within 3 km of each other in the last 14 days."""
    pts = sorted(_cases(HOTSPOT_DAYS), key=lambda c: c.created_at)
    used: set[int] = set()
    out = []
    with get_session() as s:
        alerts = s.exec(select(SurveillanceAlert)).all()
    for c in pts:
        if c.id in used:
            continue
        group = [o for o in pts if o.id not in used and geo.haversine_km(c.lat, c.lng, o.lat, o.lng) <= HOTSPOT_KM]
        if len(group) >= HOTSPOT_MIN:
            used |= {g.id for g in group}
            lat = round(sum(g.lat for g in group) / len(group), 4)
            lng = round(sum(g.lng for g in group) / len(group), 4)
            district, province = geo.nearest_district(lat, lng)
            alerted = next((a for a in alerts if geo.haversine_km(a.lat, a.lng, lat, lng) <= HOTSPOT_KM), None)
            out.append({"district": district, "province": province, "lat": lat, "lng": lng, "count": len(group),
                        "cases": [g.code for g in group], "first": min(g.created_at for g in group),
                        "last": max(g.created_at for g in group), "alerted_at": alerted.created_at if alerted else None})
    return out


def overview() -> dict:
    now = clock.now()
    cases = _cases(30)
    by_district: dict[str, dict] = {}
    for c in cases:
        d, p = geo.nearest_district(c.lat, c.lng)
        row = by_district.setdefault(d, {"district": d, "province": p, "bites": 0, "yes": 0, "no": 0})
        row["bites"] += 1
    with get_session() as s:
        facs = {f.id: f for f in s.exec(select(Facility)).all()}
        replies = s.exec(select(StockReply).join(Case, StockReply.case_id == Case.id).where(
            StockReply.replied_at >= now - timedelta(days=7), Case.chat_id.notlike("eval-%"))).all()
    for r in replies:
        f = facs.get(r.facility_id)
        if not f:
            continue
        d, p = geo.nearest_district(f.lat, f.lng)
        row = by_district.setdefault(d, {"district": d, "province": p, "bites": 0, "yes": 0, "no": 0})
        row[r.answer] += 1
    yes = sum(r.answer == "yes" for r in replies)
    no = sum(r.answer == "no" for r in replies)
    spots = hotspots()
    return {
        "bites_30d": len(cases), "districts": len({r["district"] for r in by_district.values() if r["bites"]}),
        "hotspots": spots, "stockout_rate": round(no / (yes + no) * 100) if yes + no else None,
        "points": [{"code": c.code, "lat": c.lat, "lng": c.lng, "status": c.status} for c in cases],
        "districts_table": sorted(by_district.values(), key=lambda r: (-r["bites"], r["district"])),
    }
