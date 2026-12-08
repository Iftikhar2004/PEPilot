"""Distance, ETA, directions links, an offline gazetteer of Pakistani districts, and a free online fallback
(OpenStreetMap Nominatim) for any other village. No paid geocoding API."""
import logging
import math
import re
from typing import Optional

import httpx

from ..content.districts import DISTRICTS

log = logging.getLogger("pepilot.geo")

# Approximate town centres (synthetic demo region). English, Roman Urdu and Urdu spellings.
GAZETTEER: dict[str, tuple[float, float]] = {
    "shikarpur": (27.955, 68.638), "شکارپور": (27.955, 68.638),
    "lakhi": (27.849, 68.699), "لکھی": (27.849, 68.699),
    "garhi yasin": (27.906, 68.512), "گڑھی یاسین": (27.906, 68.512),
    "khanpur": (28.025, 68.720), "خانپور": (28.025, 68.720),
    "jagan": (27.990, 68.580),
    "madeji": (27.745, 68.455),
    "rohri": (27.690, 68.900), "روہڑی": (27.690, 68.900),
    "sukkur": (27.705, 68.857), "سکھر": (27.705, 68.857),
    "sultankot": (27.860, 68.780),
    "ratodero": (27.800, 68.290),
    "larkana": (27.557, 68.226), "لاڑکانہ": (27.557, 68.226),
    "chak": (27.860, 68.830),
}
for _code, _en, _ur, _prov, _lat, _lng in DISTRICTS:
    GAZETTEER.setdefault(_en.lower(), (_lat, _lng))
    GAZETTEER.setdefault(_ur, (_lat, _lng))
GAZETTEER.update({"pindi": GAZETTEER["rawalpindi"], "mingora": GAZETTEER["swat"], "di khan": GAZETTEER["dera ismail khan"],
                  "dg khan": GAZETTEER["dera ghazi khan"], "d.i. khan": GAZETTEER["dera ismail khan"], "d.g. khan": GAZETTEER["dera ghazi khan"], "faisalabad": GAZETTEER["faisalabad"], "lyallpur": GAZETTEER["faisalabad"]})

_online_cache: dict[str, Optional[tuple[float, float, str]]] = {}


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def road_km(straight_km: float) -> float:
    """Straight-line distance x 1.3 is a common rough road-distance factor (stated as an estimate)."""
    return round(straight_km * 1.3, 1)


def eta_minutes(km: float) -> int:
    return int(round(km / 30 * 60 + 5))  # ~30 km/h on rural roads + 5 min


def directions_link(lat: float, lng: float, dlat: float, dlng: float) -> str:
    return f"https://www.google.com/maps/dir/?api=1&origin={lat},{lng}&destination={dlat},{dlng}"


def lookup_place(text: Optional[str]) -> Optional[tuple[float, float, str]]:
    if not text:
        return None
    t = text.lower()
    for name in sorted(GAZETTEER, key=len, reverse=True):
        if re.search(rf"(?<!\w){re.escape(name)}(?!\w)", t):
            lat, lng = GAZETTEER[name]
            return lat, lng, name
    return None


async def geocode_online(text: str) -> Optional[tuple[float, float, str]]:
    """Free fallback for villages not in the gazetteer: OpenStreetMap Nominatim, limited to Pakistan.
    Results are cached; failures just return None (the agent then asks for a location pin)."""
    key = (text or "").strip().lower()
    if not key or len(key) > 80:
        return None
    if key in _online_cache:
        return _online_cache[key]
    hit = None
    try:
        async with httpx.AsyncClient(timeout=6, headers={"User-Agent": "PEPilot-demo/1.0"}) as client:
            r = await client.get("https://nominatim.openstreetmap.org/search",
                                 params={"q": text, "countrycodes": "pk", "format": "json", "limit": 1})
            data = r.json() if r.status_code == 200 else []
        if data:
            hit = (float(data[0]["lat"]), float(data[0]["lon"]), data[0].get("display_name", text).split(",")[0])
    except Exception as e:
        log.warning("online geocoding failed: %s", e)
    _online_cache[key] = hit
    return hit


def nearest_district(lat: float, lng: float) -> tuple[str, str]:
    """(district name, province) closest to a point, for surveillance grouping."""
    best = min(DISTRICTS, key=lambda d: haversine_km(lat, lng, d[4], d[5]))
    if haversine_km(lat, lng, 27.955, 68.638) < haversine_km(lat, lng, best[4], best[5]):
        return "Shikarpur", "Sindh"
    return best[1], best[3]
