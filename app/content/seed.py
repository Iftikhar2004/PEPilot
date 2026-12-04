"""Synthetic facilities around Shikarpur / Sukkur / Larkana (Sindh).
Names, locations and stock are DEMO DATA, clearly labelled as synthetic everywhere in the UI."""
from sqlmodel import select

from ..core.database import get_session
from ..models import Facility

FACILITIES = [
    # code, name, type, lat, lng, open, close, offers_rig
    ("A", "Demo BHU Lakhi (synthetic)", "BHU", 27.849, 68.699, 8, 14, False),
    ("B", "Demo RHC Garhi Yasin (synthetic)", "RHC", 27.906, 68.512, 8, 20, False),
    ("C", "Demo THQ Hospital Khanpur (synthetic)", "THQ", 28.025, 68.720, 0, 24, False),
    ("D", "Demo DHQ Hospital Shikarpur (synthetic)", "DHQ", 27.960, 68.640, 0, 24, True),
    ("E", "Demo BHU Jagan (synthetic)", "BHU", 27.990, 68.580, 8, 14, False),
    ("F", "Demo RHC Madeji (synthetic)", "RHC", 27.745, 68.455, 8, 20, False),
    ("G", "Demo THQ Hospital Rohri (synthetic)", "THQ", 27.690, 68.900, 0, 24, False),
    ("H", "Demo Civil Hospital Sukkur (synthetic)", "Teaching", 27.705, 68.857, 0, 24, True),
    ("I", "Demo BHU Sultankot (synthetic)", "BHU", 27.860, 68.780, 8, 14, False),
    ("J", "Demo THQ Hospital Ratodero (synthetic)", "THQ", 27.800, 68.290, 0, 24, False),
    ("K", "Demo Teaching Hospital Larkana (synthetic)", "Teaching", 27.557, 68.226, 0, 24, True),
    ("L", "Demo RHC Chak (synthetic)", "RHC", 27.860, 68.830, 8, 20, False),
]

REFERRAL = ("R", "Demo Referral Hospital, Karachi rabies clinic (synthetic)", "Referral", 24.860, 67.010, 0, 24, True)

# A village near Shikarpur, used by the dashboard simulator as the default bite location.
DEMO_BITE_LOCATION = (27.915, 68.600)


def seed_facilities() -> None:
    with get_session() as s:
        if s.exec(select(Facility)).first():
            return
        for code, name, typ, lat, lng, o, c, rig in FACILITIES:
            s.add(Facility(code=code, name=name, type=typ, lat=lat, lng=lng, open_hour=o, close_hour=c, offers_rig=rig))
        code, name, typ, lat, lng, o, c, rig = REFERRAL
        s.add(Facility(code=code, name=name, type=typ, lat=lat, lng=lng, open_hour=o, close_hour=c, offers_rig=rig, is_referral=True))
        s.commit()
