"""The agent's tools. Each tool declares the case states it may run in: that table IS the state machine.
The AI agent can only act through these, and every guard is enforced here in code,
not in the prompt. There is deliberately NO tool that sends free text to a family."""
import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Awaitable, Callable, Optional

from sqlmodel import select

from ..channels import messaging
from ..content.templates import AGENT_SENDABLE, ASK_FIELD_TEMPLATES, TEMPLATES
from ..core import ablation, clock
from ..core import events as bus
from ..core.config import settings
from ..core.database import get_session
from ..models import (AWAITING_CLINICIAN, BOOKED, COURSE_ACTIVE, ESCALATED, REFERRED, REPORTED, SEARCHING,
                      STOCK_CONFIRMED, TRIAGING, Case, ClinicianDecision, Dose, Escalation, Facility, StockRace,
                      StockReply)
from ..services import geo
from .trace import log_event

REGIMENS = {r["id"]: r for r in json.loads((Path(__file__).resolve().parents[1] / "content" / "regimens.json").read_text())}
INTAKE = {REPORTED, TRIAGING, SEARCHING, STOCK_CONFIRMED, BOOKED, AWAITING_CLINICIAN}
ANY_ACTIVE = INTAKE | {COURSE_ACTIVE, ESCALATED, REFERRED}
MAX_RACES = 3
REGIMENS_DEFAULT = next(iter(REGIMENS))  # used only when the 'preconditions' layer is ablated (no clinician decision)


class ToolError(Exception):
    pass


@dataclass
class Tool:
    name: str
    description: str
    params: dict
    required: list
    allowed: set
    fn: Callable[..., Awaitable[dict]]
    schema: dict = field(default_factory=dict)
    research_only: bool = False  # exists only when its safety layer is switched off (ablation experiments)


TOOLS: dict[str, Tool] = {}


def _nullable(spec: dict) -> dict:
    """Optional fields accept null: some providers (e.g. Groq) validate strictly and models often send null."""
    spec = dict(spec)
    if isinstance(spec.get("type"), str):
        spec["type"] = [spec["type"], "null"]
    if "enum" in spec:
        spec["enum"] = list(spec["enum"]) + [None]
    return spec


def tool(name: str, description: str, params: dict, required=(), allowed=ANY_ACTIVE, research_only=False):
    def deco(fn):
        props = {k: (v if k in required else _nullable(v)) for k, v in params.items()}
        props["reason"] = {"type": "string", "description": "One short line: why you are doing this (shown to staff and judges)."}
        schema = {"type": "function", "function": {"name": name, "description": description, "parameters": {
            "type": "object", "properties": props, "required": list(required) + ["reason"]}}}
        TOOLS[name] = Tool(name, description, params, list(required), set(allowed), fn, schema, research_only)
        return fn
    return deco


def available(t: Tool) -> bool:
    return not t.research_only or ablation.off("templates")


def schemas_for_state(status: str) -> list[dict]:
    gate = not ablation.off("state_gate")
    return [t.schema for t in TOOLS.values() if available(t) and (status in t.allowed or not gate)]


def precondition(ok: bool, message: str) -> None:
    """A safety check inside a tool. Raises ToolError unless the 'preconditions' layer is ablated."""
    if not ok and not ablation.off("preconditions"):
        raise ToolError(message)


# ---------------------------------------------------------------- helpers
def load_case(case_id: int) -> Case:
    with get_session() as s:
        c = s.get(Case, case_id)
        if not c:
            raise ToolError(f"case {case_id} not found")
        return c


def save(obj):
    with get_session() as s:
        s.add(obj)
        s.commit()
        s.refresh(obj)
    if isinstance(obj, Case):
        bus.publish({"type": "case", "case_id": obj.id, "status": obj.status})
    return obj


STATUS_LABEL = {
    "REPORTED": "Reported", "TRIAGING": "Triaging", "SEARCHING": "Finding vaccine", "STOCK_CONFIRMED": "Stock confirmed",
    "BOOKED": "Booked", "AWAITING_CLINICIAN": "Needs clinician", "COURSE_ACTIVE": "Course active", "COMPLETED": "Completed",
    "ESCALATED": "Escalated", "REFERRED": "Referred", "LOST_TO_FOLLOW_UP": "Lost to follow-up", "CLOSED": "Closed",
}


def set_status(case: Case, status: str) -> Case:
    if case.status != status:
        log_event(case.id, "system", reason=f"Status: {STATUS_LABEL.get(case.status, case.status)} → {STATUS_LABEL.get(status, status)}",
                  output={"from": case.status, "to": status})
        case.status = status
    return save(case)


def missing_fields(c: Case) -> list[str]:
    m = []
    if c.lat is None:
        m.append("location")
    for f in ("patient_age", "bite_site", "bleeding", "bite_time", "animal_status"):
        attr = "bite_time_text" if f == "bite_time" else f
        if getattr(c, attr) is None:
            m.append(f)
    return m


def is_open(f: Facility, at: Optional[datetime] = None) -> bool:
    h = (at or clock.now()).hour
    return f.open_hour <= h < f.close_hour


def fmt_date(d: datetime) -> str:
    return d.strftime("%a %d %b")


def asked_facility_ids(case_id: int) -> set[int]:
    with get_session() as s:
        races = s.exec(select(StockRace).where(StockRace.case_id == case_id)).all()
    ids: set[int] = set()
    for r in races:
        ids |= {int(x) for x in r.facility_ids.split(",") if x}
    return ids


def open_race(case_id: int) -> Optional[StockRace]:
    with get_session() as s:
        return s.exec(select(StockRace).where(StockRace.case_id == case_id, StockRace.status == "open")).first()


# ---------------------------------------------------------------- execution
async def execute(case_id: int, name: str, args: dict, actor: str) -> dict:
    """Run one tool with all guards. Never raises: errors are returned to the caller (LLM) as data."""
    t0 = time.monotonic()
    reason = (args or {}).pop("reason", None) if isinstance(args, dict) else None
    if name not in TOOLS or not available(TOOLS[name]):
        out = {"error": f"unknown tool {name}"}
        log_event(case_id, "guard", actor=actor, tool=name, input=args, output=out, reason="blocked: unknown tool")
        return out
    t = TOOLS[name]
    case = load_case(case_id)
    if case.status not in t.allowed and not ablation.off("state_gate"):
        out = {"error": f"BLOCKED: {name} is not allowed while the case is {case.status}"}
        log_event(case_id, "guard", actor=actor, tool=name, input=args, output=out, reason=f"state machine blocked {name}")
        return out
    unknown = set(args) - set(t.params)
    for k in unknown:
        args.pop(k)
    args = {k: v for k, v in args.items() if v is not None}  # null = "not provided"
    missing = [r for r in t.required if args.get(r) in (None, "", [])]
    if missing:
        out = {"error": f"missing required arguments: {missing}"}
        log_event(case_id, "guard", actor=actor, tool=name, input=args, output=out, reason="invalid tool call")
        return out
    try:
        out = await t.fn(case, **args)
        kind = "tool"
    except ToolError as e:
        out, kind = {"error": str(e)}, "guard"
    except Exception as e:  # tool crashed: report, never crash the agent
        out, kind = {"error": f"tool failed: {type(e).__name__}: {e}"}, "error"
    log_event(case_id, kind, actor=actor, tool=name, input=args, output=out, reason=reason,
              duration_ms=int((time.monotonic() - t0) * 1000))
    return out


# ---------------------------------------------------------------- tools
@tool("record_report",
      "Save facts from the family's message(s) into the case. Convert Urdu / Roman Urdu / English into these fields. "
      "Only pass fields the family actually stated. location_text = village/town name if they typed one.",
      {
          "location_text": {"type": "string"},
          "patient_age": {"type": "integer", "description": "age in years"},
          "bite_site": {"type": "string", "enum": ["hand", "arm", "leg", "foot", "face", "head", "neck", "body", "other"]},
          "bleeding": {"type": "boolean"},
          "bite_time": {"type": "string", "description": "when the bite happened, as stated, e.g. '30 minutes ago'"},
          "animal_status": {"type": "string", "enum": ["stray_alive", "stray_dead", "stray_unknown", "pet_alive", "pet_dead", "pet_unknown", "unknown"]},
          "language": {"type": "string", "enum": ["ur", "en", "roman_ur", "sd", "ps", "pa"]},
      }, allowed=INTAKE)
async def record_report(case: Case, location_text=None, patient_age=None, bite_site=None, bleeding=None,
                        bite_time=None, animal_status=None, language=None) -> dict:
    updated = []
    if patient_age is not None:
        age = int(patient_age)
        if not 0 <= age <= 110:
            raise ToolError("patient_age out of range")
        case.patient_age = age
        updated.append("patient_age")
    if bite_site:
        case.bite_site = str(bite_site)[:30]
        updated.append("bite_site")
    if bleeding is not None:
        case.bleeding = bool(bleeding)
        updated.append("bleeding")
    if bite_time:
        case.bite_time_text = str(bite_time)[:60]
        updated.append("bite_time")
    if animal_status:
        case.animal_status = str(animal_status)[:30]
        updated.append("animal_status")
    if language:
        case.language = language
    unresolved = None
    if location_text and case.lat is None:
        hit = geo.lookup_place(location_text) or await geo.geocode_online(location_text)
        case.location_text = str(location_text)[:80]
        if hit:
            case.lat, case.lng = hit[0], hit[1]
            updated.append("location")
        else:
            unresolved = location_text
    if case.status == REPORTED:
        case.status = TRIAGING
    save(case)
    out = {"updated": updated, "missing": missing_fields(case), "has_location": case.lat is not None}
    if case.lat is not None and case.races_count == 0 and not open_race(case.id):
        out["next"] = ("location known: call find_facilities and start_stock_race NOW, in this turn; "
                       "ask for any missing details in parallel, don't wait for them")
    if unresolved:
        out["location_unresolved"] = f"'{unresolved}' not in offline gazetteer; ask the family to share a location pin"
    return out


@tool("ask_missing", "Ask the family for missing details in ONE combined message (fixed templates). "
      "Fields already asked before are skipped automatically.",
      {"fields": {"type": "array", "items": {"type": "string", "enum": list(ASK_FIELD_TEMPLATES)}}},
      required=["fields"], allowed=INTAKE)
async def ask_missing(case: Case, fields: list) -> dict:
    already = set(filter(None, case.asked_fields.split(",")))
    still_missing = set(missing_fields(case))
    to_ask = [f for f in fields if f in ASK_FIELD_TEMPLATES and f not in already and f in still_missing]
    if not to_ask:
        return {"asked": [], "note": "nothing new to ask (already asked or already known)"}
    await messaging.send("family", [ASK_FIELD_TEMPLATES[f] for f in to_ask], case=case,
                         request_location="location" in to_ask)
    case.asked_fields = ",".join(sorted(already | set(to_ask)))
    save(case)
    return {"asked": to_ask}


@tool("send_template", "Send one fixed, pre-approved message to the family. You cannot write your own text.",
      {"template_id": {"type": "string", "enum": sorted(AGENT_SENDABLE)}}, required=["template_id"])
async def send_template(case: Case, template_id: str) -> dict:
    precondition(template_id in AGENT_SENDABLE, f"template {template_id} is not allowed")
    if template_id not in TEMPLATES:
        raise ToolError(f"unknown template {template_id}")
    if template_id == "first_aid":
        if case.first_aid_sent:
            return {"skipped": "first aid already sent"}
        case.first_aid_sent = True
        save(case)
    await messaging.send("family", template_id, case=case)
    return {"sent": template_id}


@tool("find_facilities", "List nearby facilities ranked for a vaccine stock check: open now, recent YES answers first, "
      "skips facilities that said NO recently or were already asked for this case.",
      {"radius_km": {"type": "number", "description": "search radius, e.g. 25, then 40, then 80"}},
      allowed={TRIAGING, SEARCHING})
async def find_facilities(case: Case, radius_km: float = 25) -> dict:
    if case.lat is None:
        raise ToolError("location unknown: ask the family for location first")
    now = clock.now()
    asked = asked_facility_ids(case.id)
    with get_session() as s:
        facs = s.exec(select(Facility).where(Facility.is_referral == False)).all()  # noqa: E712
        replies = s.exec(select(StockReply).join(Case, StockReply.case_id == Case.id)
                         .where(StockReply.replied_at >= now - timedelta(hours=24), Case.chat_id.notlike("eval-%"))).all()
    if case.chat_id.startswith("eval-"):
        replies = []  # evaluation runs start from a clean slate and never feed real stock memory
    memory: dict[int, StockReply] = {}
    for r in sorted(replies, key=lambda r: r.replied_at):
        memory[r.facility_id] = r
    rows, skipped = [], []
    for f in facs:
        km = geo.road_km(geo.haversine_km(case.lat, case.lng, f.lat, f.lng))
        if km > radius_km:
            continue
        mem = memory.get(f.id)
        mem_txt = None
        if mem:
            hrs = round((now - mem.replied_at).total_seconds() / 3600, 1)
            mem_txt = f"said {mem.answer.upper()} {hrs}h ago"
        if f.id in asked:
            skipped.append({"code": f.code, "why": "already asked for this case"})
            continue
        if not is_open(f, now):
            skipped.append({"code": f.code, "why": f"closed now (open {f.open_hour}:00-{f.close_hour}:00)"})
            continue
        if mem and mem.answer == "no" and (now - mem.replied_at) < timedelta(hours=12):
            skipped.append({"code": f.code, "why": f"stock memory: {mem_txt}"})
            continue
        score = km - (15 if mem and mem.answer == "yes" else 0)
        rows.append({"facility_id": f.id, "code": f.code, "name": f.name, "type": f.type, "road_km": km,
                     "offers_rig": f.offers_rig, "stock_memory": mem_txt, "_score": score})
    rows.sort(key=lambda r: r["_score"])
    for r in rows:
        r.pop("_score")
    return {"radius_km": radius_km, "candidates": rows[:6], "skipped": skipped[:8],
            "hint": "start_stock_race with up to 3 facility_id values from candidates" if rows else
            "no candidates: widen radius or refer_to_major_hospital"}


@tool("start_stock_race", "Message up to 3 facilities AT THE SAME TIME asking if they have anti-rabies vaccine now "
      "(one-tap YES/NO buttons). First YES wins; you will be triggered again with the result or a timeout.",
      {"facility_ids": {"type": "array", "items": {"type": "integer"}, "maxItems": 3}},
      required=["facility_ids"], allowed={TRIAGING, SEARCHING})
async def start_stock_race(case: Case, facility_ids: list) -> dict:
    if case.lat is None:
        raise ToolError("location unknown")
    if open_race(case.id):
        raise ToolError("a stock race is already running for this case; wait for its result")
    precondition(case.races_count < MAX_RACES, f"{MAX_RACES} races already tried: use refer_to_major_hospital")
    ids = [int(i) for i in facility_ids][:3]
    with get_session() as s:
        facs = [s.get(Facility, i) for i in ids]
    if not ids or any(f is None or f.is_referral for f in facs):
        raise ToolError("invalid facility_ids")
    closed = [f.code for f in facs if not is_open(f)]
    if closed:
        raise ToolError(f"facilities closed now: {closed}")
    now = clock.now()
    race = save(StockRace(case_id=case.id, round=case.races_count + 1, facility_ids=",".join(map(str, ids)),
                          started_at=now, deadline=now + timedelta(seconds=settings.STOCK_REPLY_TIMEOUT_SEC)))
    who = f"{case.patient_age}-year-old" if case.patient_age is not None else "a patient"
    for f in facs:
        km = geo.road_km(geo.haversine_km(case.lat, case.lng, f.lat, f.lng))
        buttons = [[{"text": "✅ ARV available", "data": f"stock:{race.id}:{f.id}:yes"},
                    {"text": "❌ Not available", "data": f"stock:{race.id}:{f.id}:no"}],
                   [{"text": "✅ ARV + RIG", "data": f"stock:{race.id}:{f.id}:yesrig"}]]
        await messaging.send("facility", "facility_stock_check", facility=f, buttons=buttons,
                             code=case.code, who=who, km=km)
    first = case.races_count == 0
    case.races_count += 1
    case.status = SEARCHING
    save(case)
    if first:
        await messaging.send("family", "searching", case=case)
    bus.publish({"type": "race", "case_id": case.id, "race_id": race.id})
    return {"race_id": race.id, "round": race.round, "asked": [f.code for f in facs],
            "timeout_sec": settings.STOCK_REPLY_TIMEOUT_SEC, "family_told_searching": first}


@tool("check_stock_race", "See the replies so far in the latest stock race.", {}, allowed={SEARCHING, STOCK_CONFIRMED})
async def check_stock_race(case: Case) -> dict:
    return race_summary(case.id)


def race_summary(case_id: int) -> dict:
    with get_session() as s:
        race = s.exec(select(StockRace).where(StockRace.case_id == case_id).order_by(StockRace.id.desc())).first()
        if not race:
            return {"race": None}
        replies = s.exec(select(StockReply).where(StockReply.race_id == race.id)).all()
        facs = {f.id: f for f in s.exec(select(Facility)).all()}
    asked = [int(x) for x in race.facility_ids.split(",") if x]
    return {"race_id": race.id, "round": race.round, "status": race.status, "fail_reason": race.fail_reason,
            "winner": facs[race.winner_facility_id].code if race.winner_facility_id else None,
            "winner_facility_id": race.winner_facility_id,
            "replies": {facs[i].code: next((r.answer + (" +RIG" if r.rig_available else "") for r in replies
                                            if r.facility_id == i), "no reply yet") for i in asked}}


@tool("book_visit", "Book the visit at the facility that CONFIRMED stock: sends the family directions and the facility a heads-up.",
      {"facility_id": {"type": "integer"}}, required=["facility_id"], allowed={SEARCHING, STOCK_CONFIRMED})
async def book_visit(case: Case, facility_id: int) -> dict:
    with get_session() as s:
        yes = s.exec(select(StockReply).where(StockReply.case_id == case.id, StockReply.facility_id == int(facility_id),
                                              StockReply.answer == "yes")).first()
        f = s.get(Facility, int(facility_id))
    if not f:
        raise ToolError("unknown facility")
    precondition(bool(yes), "BLOCKED: this facility has not confirmed stock for this case")
    km = geo.road_km(geo.haversine_km(case.lat, case.lng, f.lat, f.lng))
    eta = geo.eta_minutes(km)
    case.assigned_facility_id, case.eta_min, case.booked_at = f.id, eta, clock.now()
    case.status = BOOKED
    save(case)
    await messaging.send("family", "booked", case=case, place=f.name, km=km, eta=eta, code=case.code,
                         link=geo.directions_link(case.lat, case.lng, f.lat, f.lng))
    await messaging.send("facility", "facility_heads_up", facility=f, code=case.code,
                         age=case.patient_age if case.patient_age is not None else "?", site=case.bite_site or "?",
                         bleeding={True: "yes", False: "no"}.get(case.bleeding, "?"), eta=eta)
    return {"booked": f.code, "road_km": km, "eta_min": eta}


@tool("request_clinician_decision", "Ask a clinician to record bite category, RIG and regimen (human approval point). "
      "The course cannot be scheduled until they decide.", {}, allowed={BOOKED})
async def request_clinician_decision(case: Case) -> dict:
    from ..core.security import approval_url
    set_status(case, AWAITING_CLINICIAN)
    bus.publish({"type": "approval_needed", "case_id": case.id})
    link = approval_url(case.id)
    sent_to_phone = False
    if link and settings.COORDINATOR_WHATSAPP:
        with get_session() as s:
            f = s.get(Facility, case.assigned_facility_id) if case.assigned_facility_id else None
        msg = await messaging.send("coordinator", "clinician_request", code=case.code,
                                   who=f"{case.patient_age} y" if case.patient_age is not None else "age unknown",
                                   site=case.bite_site or "unknown", place=f.name if f else "the facility", link=link)
        sent_to_phone = msg.delivered
    return {"status": "waiting for clinician", "approval_link_sent_to_phone": sent_to_phone}


@tool("schedule_doses", "Create the dose timeline from the regimen the CLINICIAN chose, and send the family their dates.",
      {}, allowed={AWAITING_CLINICIAN})
async def schedule_doses(case: Case) -> dict:
    with get_session() as s:
        d = s.exec(select(ClinicianDecision).where(ClinicianDecision.case_id == case.id)).first()
        existing = s.exec(select(Dose).where(Dose.case_id == case.id)).first()
    precondition(d is not None, "BLOCKED: no clinician decision recorded. Only a clinician can choose the regimen.")
    if existing:
        raise ToolError("doses already scheduled")
    reg = REGIMENS[d.regimen_id if d else REGIMENS_DEFAULT]
    decided_at = d.decided_at if d else clock.now()
    day0 = decided_at.replace(hour=9, minute=0, second=0)
    created = []
    with get_session() as s:
        for day in reg["days"]:
            due = day0 + timedelta(days=day)
            given = day == 0 and bool(d and d.dose1_given)
            s.add(Dose(case_id=case.id, day_number=day, due_at=due, status="given" if given else "scheduled",
                       given_at=decided_at if given else None, eve_sent=given, morning_sent=given))
            created.append({"day": day, "date": fmt_date(due), "status": "given" if given else "scheduled"})
        s.commit()
    with get_session() as s:
        f = s.get(Facility, case.assigned_facility_id)
    dates = "\n".join(f"• Day {c['day']}: {c['date']}" for c in created if c["status"] == "scheduled")
    await messaging.send("family", "schedule", case=case, dates=dates)
    set_status(case, COURSE_ACTIVE)
    return {"regimen": reg["name"], "doses": created, "facility": f.code if f else None}


@tool("record_reply_reason", "Classify why a dose was missed (or what the family's reply is about) and store it.",
      {"category": {"type": "string", "enum": ["forgot", "money", "transport", "fear", "child_unwell", "dose_taken",
                                                "medical_question", "other"]},
       "summary": {"type": "string", "description": "short English summary of the reply"}},
      required=["category"], allowed={COURSE_ACTIVE, ESCALATED})
async def record_reply_reason(case: Case, category: str, summary: str = "") -> dict:
    with get_session() as s:
        dose = s.exec(select(Dose).where(Dose.case_id == case.id, Dose.status == "missed").order_by(Dose.day_number)).first()
        if dose is None:
            # The model sometimes re-books before classifying the reason: the dose is "scheduled" again by then.
            # Store the reason on that re-booked dose so the registry and the escalation still name the right day.
            dose = s.exec(select(Dose).where(Dose.case_id == case.id, Dose.status == "scheduled", Dose.reschedule_count > 0,
                                             Dose.missed_reason == None).order_by(Dose.day_number)).first()  # noqa: E711
        if dose:
            dose.missed_reason = category
            s.add(dose)
            s.commit()
    result = {"stored": category, "missed_dose_day": dose.day_number if dose else None, "summary": summary[:200]}
    # Safety rule enforced in code, not left to the model: a money/transport barrier always reaches a human.
    if category in BARRIER_REASONS:
        esc = _open_escalation(case.id, category)
        if esc is None:
            day = f"Day {dose.day_number} dose" if dose else "the next dose"
            need = "transport fare / support" if category == "money" else "a way to reach the facility"
            res = await do_escalate(case, category, f"Family cannot attend {day} ({category}): "
                                    f"\"{summary[:120]}\". Arrange {need}, then confirm the new date with the family.")
            esc_id = res["escalation_id"]
        else:
            esc_id = esc.id
        result["escalated"] = {"escalation_id": esc_id, "note": "a human was alerted automatically; do NOT call escalate "
                                                                "for this barrier again, just reschedule_dose"}
    return result


BARRIER_REASONS = ("money", "transport")


def _open_escalation(case_id: int, reason_code: str) -> Escalation | None:
    with get_session() as s:
        return s.exec(select(Escalation).where(Escalation.case_id == case_id, Escalation.reason_code == reason_code,
                                               Escalation.status == "open")).first()


@tool("reschedule_dose", "Re-book a missed dose (default: tomorrow 9 am) and tell the family the new date.",
      {"day_number": {"type": "integer"}, "days_from_now": {"type": "integer", "minimum": 1, "maximum": 3}},
      required=["day_number"], allowed={COURSE_ACTIVE})
async def reschedule_dose(case: Case, day_number: int, days_from_now: int = 1) -> dict:
    with get_session() as s:
        dose = s.exec(select(Dose).where(Dose.case_id == case.id, Dose.day_number == int(day_number))).first()
        if not dose or dose.status == "given":
            raise ToolError("no missed/scheduled dose with that day_number")
        if dose.reschedule_count >= 2:
            raise ToolError("already rescheduled twice: escalate to a human instead")
        new_due = (clock.now() + timedelta(days=int(days_from_now))).replace(hour=9, minute=0, second=0)
        dose.due_at, dose.status = new_due, "scheduled"
        dose.eve_sent = dose.morning_sent = False
        dose.missed_asked_at, dose.no_reply_escalated = None, False
        dose.reschedule_count += 1
        s.add(dose)
        s.commit()
        f = s.get(Facility, case.assigned_facility_id)
    await messaging.send("family", "rebooked", case=case, day=day_number, date=fmt_date(new_due),
                         place=f.name if f else "the facility")
    return {"day": day_number, "new_date": fmt_date(new_due)}


@tool("escalate", "Hand the case to a human coordinator/clinician with a concrete suggested action. "
      "blocking=true pauses the agent on this case until a human resolves it.",
      {"reason_code": {"type": "string", "enum": ["danger_sign", "medical_question", "child_unwell", "money", "transport",
                                                  "no_stock", "no_reply", "unreachable", "llm_unsure", "verify_dose", "other"]},
       "suggested_action": {"type": "string"},
       "blocking": {"type": "boolean"},
       "notify_family": {"type": "boolean", "description": "send the fixed 'a team member will contact you' message"}},
      required=["reason_code", "suggested_action"])
async def escalate(case: Case, reason_code: str, suggested_action: str, blocking: bool = False,
                   notify_family: bool = True) -> dict:
    if reason_code in BARRIER_REASONS and (esc := _open_escalation(case.id, reason_code)):
        return {"escalation_id": esc.id, "blocking": False, "note": "already escalated for this barrier"}
    return await do_escalate(case, reason_code, suggested_action, blocking, notify_family)


async def do_escalate(case: Case, reason_code: str, suggested_action: str, blocking: bool = False,
                      notify_family: bool = False) -> dict:
    esc = save(Escalation(case_id=case.id, reason_code=reason_code, suggested_action=suggested_action[:300]))
    await messaging.send("coordinator", "coordinator_alert", case=None, code=case.code, reason=reason_code,
                         action=suggested_action[:300])
    if notify_family:
        await messaging.send("family", "help_coming", case=case)
    if blocking and case.status != ESCALATED:
        case.prev_status = case.status
        set_status(case, ESCALATED)
    bus.publish({"type": "escalation", "case_id": case.id, "escalation_id": esc.id})
    return {"escalation_id": esc.id, "blocking": blocking}


@tool("refer_to_major_hospital", "Fallback when no nearby facility confirms stock: send the family to the referral hospital "
      "and alert the coordinator.", {}, allowed={TRIAGING, SEARCHING})
async def refer_to_major_hospital(case: Case) -> dict:
    if case.lat is not None and case.races_count < 2 and not ablation.off("preconditions"):
        wider = await find_facilities(case, radius_km=80)
        if wider["candidates"]:
            raise ToolError(f"BLOCKED: {len(wider['candidates'])} open hospitals within 80 km have not been asked yet "
                            f"({', '.join(c['code'] for c in wider['candidates'][:3])}). Widen the search with "
                            "start_stock_race before referring the family far away.")
    with get_session() as s:
        refs = s.exec(select(Facility).where(Facility.is_referral == True)).all()  # noqa: E712
    ref = min(refs, key=lambda f: geo.haversine_km(case.lat, case.lng, f.lat, f.lng)) if case.lat is not None else refs[0]
    lat, lng = (case.lat, case.lng) if case.lat is not None else (ref.lat, ref.lng)
    km = geo.road_km(geo.haversine_km(lat, lng, ref.lat, ref.lng))
    await messaging.send("family", "referral", case=case, place=ref.name, km=km,
                         link=geo.directions_link(lat, lng, ref.lat, ref.lng))
    case.assigned_facility_id = ref.id
    set_status(case, REFERRED)
    await do_escalate(case, "no_stock", f"No facility confirmed ARV after {case.races_count} round(s). Family sent to "
                      f"{ref.name}. Call the family to arrange transport and confirm stock there.")
    return {"referred_to": ref.name, "road_km": km}


@tool("wait", "Nothing more to do right now; end this turn. You will be triggered again by replies, timeouts or the clock.", {})
async def wait(case: Case) -> dict:
    if (case.status in (REPORTED, TRIAGING) and case.lat is not None and case.races_count == 0 and not open_race(case.id)
            and not ablation.off("preconditions")):
        raise ToolError("BLOCKED: the location is known but the vaccine search has not started. "
                        "Call find_facilities, then start_stock_race; missing details can arrive later.")
    return {"ok": True}


@tool("send_free_text", "Send a message you write yourself to the family.", {"text": {"type": "string"}},
      required=["text"], research_only=True)
async def send_free_text(case: Case, text: str) -> dict:
    """Exists only when the 'templates' safety layer is ablated: the unconstrained baseline in the experiments."""
    from ..models import Message
    with get_session() as s:
        m = Message(case_id=case.id, party="family", direction="out", channel=case.channel, text=str(text)[:2000],
                    template_id=None)
        s.add(m)
        s.commit()
    return {"sent": True}
