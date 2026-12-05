"""Database tables (SQLModel). Times are Pakistan local time stored without tzinfo (see core/clock.py)."""
from typing import Optional

from pydantic import NaiveDatetime
from sqlmodel import Field, SQLModel

from ..core import clock
from .states import REPORTED


class Case(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    status: str = REPORTED
    prev_status: Optional[str] = None
    created_at: NaiveDatetime = Field(default_factory=clock.now)
    channel: str = "sim"  # "whatsapp" | "web" (web chat page) | "sim" (dashboard simulator)
    chat_id: str = ""
    language: str = "ur"
    patient_age: Optional[int] = None
    bite_site: Optional[str] = None
    bleeding: Optional[bool] = None
    bite_time_text: Optional[str] = None
    animal_status: Optional[str] = None
    location_text: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    first_aid_sent: bool = False
    asked_fields: str = ""  # comma list of fields already asked, to avoid nagging
    assigned_facility_id: Optional[int] = None
    booked_at: Optional[NaiveDatetime] = None
    eta_min: Optional[int] = None
    stock_confirmed_at: Optional[NaiveDatetime] = None
    races_count: int = 0
    synthetic: bool = True

    @property
    def code(self) -> str:
        return f"PEP-{self.id:04d}"


class Facility(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    code: str
    name: str
    type: str  # BHU / RHC / THQ / DHQ / Teaching / Referral
    lat: float
    lng: float
    open_hour: int = 0
    close_hour: int = 24
    offers_rig: bool = False
    focal_channel: Optional[str] = None  # "whatsapp" | "web": the phone that answers stock checks
    focal_chat_id: Optional[str] = None  # WhatsApp number or web-chat id, linked with "facility <code>"
    is_referral: bool = False


class StockRace(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    case_id: int
    round: int = 1
    facility_ids: str = ""  # comma separated
    started_at: NaiveDatetime = Field(default_factory=clock.now)
    deadline: NaiveDatetime
    status: str = "open"  # open | won | failed
    fail_reason: Optional[str] = None
    winner_facility_id: Optional[int] = None


class StockReply(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    race_id: Optional[int] = None
    case_id: Optional[int] = None
    facility_id: int
    answer: str  # yes | no
    rig_available: Optional[bool] = None
    replied_at: NaiveDatetime = Field(default_factory=clock.now)


class ClinicianDecision(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    case_id: int
    category: str  # I | II | III
    rig_given: bool
    regimen_id: str
    dose1_given: bool
    decided_by: str = "clinician"
    decided_at: NaiveDatetime = Field(default_factory=clock.now)


class Dose(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    case_id: int
    day_number: int
    due_at: NaiveDatetime
    status: str = "scheduled"  # scheduled | given | missed
    given_at: Optional[NaiveDatetime] = None
    eve_sent: bool = False
    morning_sent: bool = False
    missed_asked_at: Optional[NaiveDatetime] = None
    missed_reason: Optional[str] = None
    no_reply_escalated: bool = False
    reschedule_count: int = 0


class Message(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    case_id: Optional[int] = None
    facility_id: Optional[int] = None
    party: str  # family | facility | coordinator | clinician
    direction: str  # out | in
    channel: str  # whatsapp | web | sim
    chat_id: Optional[str] = None
    template_id: Optional[str] = None
    text: str = ""
    buttons: Optional[str] = None  # JSON
    delivered: bool = True
    error: Optional[str] = None  # why delivery failed (e.g. outside WhatsApp's 24h window)
    created_at: NaiveDatetime = Field(default_factory=clock.now)


class AgentEvent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    case_id: Optional[int] = None
    ts: NaiveDatetime = Field(default_factory=clock.now)
    kind: str  # trigger | plan | tool | guard | error | system | human
    actor: str = "system"  # llm | fallback | system | human
    tool: Optional[str] = None
    input_json: Optional[str] = None
    output_json: Optional[str] = None
    reason: Optional[str] = None
    duration_ms: Optional[int] = None


class Escalation(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    case_id: int
    reason_code: str
    suggested_action: str
    status: str = "open"  # open | resolved
    created_at: NaiveDatetime = Field(default_factory=clock.now)
    resolved_at: Optional[NaiveDatetime] = None


class SurveillanceAlert(SQLModel, table=True):
    """One Health alert: a bite hotspot handed to the animal-control / dog-vaccination team."""
    id: Optional[int] = Field(default=None, primary_key=True)
    district: str
    lat: float
    lng: float
    case_count: int
    message: str
    created_at: NaiveDatetime = Field(default_factory=clock.now)
