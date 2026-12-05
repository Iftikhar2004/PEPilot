"""Synthetic hospitals across Pakistan (DEMO DATA, labelled "(synthetic)" in the UI).
The original Shikarpur set (codes A-L) is kept for the demo script; every district in districts.py gets three more."""
from sqlmodel import select

from ..core.database import get_session
from ..models import Facility
from .districts import DISTRICTS, REFERRAL_CITIES

SHIKARPUR = [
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
BIG_CITIES = {"KHI", "LHE", "ISB", "PEW", "UET", "MUX", "FSD", "RWP", "HYD"}

# A village near Shikarpur, used by the dashboard simulator as the default bite location.
DEMO_BITE_LOCATION = (27.915, 68.600)
PAKISTAN_CENTER = (30.0, 69.3)


def all_facilities() -> list[tuple]:
    rows = [(*f, False) for f in SHIKARPUR]
    rows.append(("R", "Demo Referral Hospital, Karachi rabies clinic (synthetic)", "Referral", 24.860, 67.010, 0, 24, True, True))
    for code, name, _ur, _prov, lat, lng in DISTRICTS:
        main_type = "Teaching" if code in BIG_CITIES else "DHQ"
        rows += [
            (f"{code}1", f"Demo {main_type} Hospital {name} (synthetic)", main_type, lat + 0.012, lng + 0.010, 0, 24, True, False),
            (f"{code}2", f"Demo THQ Hospital {name} East (synthetic)", "THQ", lat + 0.085, lng + 0.090, 0, 24, False, False),
            (f"{code}3", f"Demo BHU {name} Rural (synthetic)", "BHU", lat - 0.075, lng - 0.065, 8, 14, False, False),
        ]
        if code in REFERRAL_CITIES and code != "KHI":
            rows.append((f"R-{code}", f"Demo Referral Hospital, {name} rabies clinic (synthetic)", "Referral",
                         lat - 0.010, lng - 0.012, 0, 24, True, True))
    return rows


def seed_facilities() -> None:
    """Idempotent: adds any facility whose code is missing (so existing databases gain new districts)."""
    with get_session() as s:
        have = {f.code for f in s.exec(select(Facility)).all()}
        for code, name, typ, lat, lng, o, c, rig, referral in all_facilities():
            if code not in have:
                s.add(Facility(code=code, name=name, type=typ, lat=lat, lng=lng, open_hour=o, close_hour=c,
                               offers_rig=rig, is_referral=referral))
        s.commit()
