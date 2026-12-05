"""Turn database rows into JSON for the dashboard and the run-log export."""
import json

from sqlmodel import select

from ..agent.tools import REGIMENS, missing_fields, race_summary
from ..agent.trace import event_dict
from ..channels.messaging import message_dict
from ..core.database import get_session
from ..models import AgentEvent, Case, ClinicianDecision, Dose, Escalation, Facility, Message, StockRace, StockReply


def case_brief(c: Case) -> dict:
    return {"id": c.id, "code": c.code, "status": c.status, "created_at": c.created_at, "channel": c.channel,
            "patient_age": c.patient_age, "bite_site": c.bite_site, "lat": c.lat, "lng": c.lng,
            "sample": c.chat_id.startswith("sample-")}


def case_row(c: Case) -> dict:
    """Case list row for the overview table: brief + hospital, next dose, progress and open escalations."""
    with get_session() as s:
        fac = s.get(Facility, c.assigned_facility_id) if c.assigned_facility_id else None
        doses = s.exec(select(Dose).where(Dose.case_id == c.id).order_by(Dose.due_at)).all()
        decided = s.exec(select(ClinicianDecision).where(ClinicianDecision.case_id == c.id)).first() is not None
        open_esc = len(s.exec(select(Escalation).where(Escalation.case_id == c.id, Escalation.status == "open")).all())
    steps = [True, c.first_aid_sent, c.stock_confirmed_at is not None, c.booked_at is not None, decided,
             c.status == "COMPLETED", c.status == "COMPLETED"]
    nxt = next((d for d in doses if d.status != "given"), None)
    return {**case_brief(c), "facility": fac.name if fac else None, "progress": round(sum(steps) / len(steps) * 100),
            "doses_given": sum(1 for d in doses if d.status == "given"), "doses_total": len(doses),
            "next_dose": {"day": nxt.day_number, "due_at": nxt.due_at, "status": nxt.status} if nxt else None,
            "open_escalations": open_esc}


def case_detail(case_id: int) -> dict:
    with get_session() as s:
        c = s.get(Case, case_id)
        if not c:
            return {}
        decision = s.exec(select(ClinicianDecision).where(ClinicianDecision.case_id == case_id)).first()
        doses = s.exec(select(Dose).where(Dose.case_id == case_id).order_by(Dose.day_number)).all()
        escs = s.exec(select(Escalation).where(Escalation.case_id == case_id).order_by(Escalation.id)).all()
        msgs = s.exec(select(Message).where(Message.case_id == case_id).order_by(Message.id)).all()
        races = s.exec(select(StockRace).where(StockRace.case_id == case_id).order_by(StockRace.id)).all()
        replies = s.exec(select(StockReply).where(StockReply.case_id == case_id)).all()
        fac = s.get(Facility, c.assigned_facility_id) if c.assigned_facility_id else None
    return {
        **case_brief(c),
        "bleeding": c.bleeding, "bite_time": c.bite_time_text, "animal_status": c.animal_status,
        "location_text": c.location_text, "language": c.language, "missing": missing_fields(c),
        "first_aid_sent": c.first_aid_sent, "eta_min": c.eta_min, "booked_at": c.booked_at,
        "stock_confirmed_at": c.stock_confirmed_at,
        "facility": {"id": fac.id, "code": fac.code, "name": fac.name, "lat": fac.lat, "lng": fac.lng} if fac else None,
        "decision": {"category": decision.category, "rig_given": decision.rig_given,
                     "regimen": REGIMENS[decision.regimen_id]["name"], "decided_at": decision.decided_at}
        if decision else None,
        "doses": [{"id": d.id, "day": d.day_number, "due_at": d.due_at, "status": d.status, "given_at": d.given_at,
                   "missed_reason": d.missed_reason, "reschedules": d.reschedule_count} for d in doses],
        "escalations": [{"id": e.id, "reason_code": e.reason_code, "suggested_action": e.suggested_action,
                         "status": e.status, "created_at": e.created_at} for e in escs],
        "messages": [message_dict(m) for m in msgs],
        "races": [{"id": r.id, "round": r.round, "status": r.status, "fail_reason": r.fail_reason,
                   "started_at": r.started_at, "deadline": r.deadline, "winner_facility_id": r.winner_facility_id,
                   "facility_ids": [int(x) for x in r.facility_ids.split(",") if x],
                   "replies": {str(x.facility_id): x.answer for x in replies if x.race_id == r.id}} for r in races],
        "latest_race": race_summary(case_id),
    }


def events_for(case_id: int) -> list[dict]:
    with get_session() as s:
        evs = s.exec(select(AgentEvent).where(AgentEvent.case_id == case_id).order_by(AgentEvent.id)).all()
    return [event_dict(e) for e in evs]


def run_log_markdown(case_id: int) -> str:
    d = case_detail(case_id)
    evs = events_for(case_id)
    lines = [f"# PEPilot run log: case {d['code']}", "", "> Demo data: facilities, patients and stock are synthetic.", "",
             f"- Final status: **{d['status']}**",
             f"- Patient: age {d['patient_age']}, bite site {d['bite_site']}, bleeding {d['bleeding']}",
             f"- Facility: {d['facility']['name'] if d['facility'] else '-'}",
             f"- Clinician decision: {json.dumps(d['decision'], default=str) if d['decision'] else '-'}", "",
             "## Agent trace", "", "| time | actor | kind | tool | reason / detail |", "|---|---|---|---|---|"]
    for e in evs:
        detail = (e["reason"] or "").replace("\n", " ").replace("|", "/")
        if e["kind"] == "tool" and e["output"]:
            detail += f" → `{json.dumps(e['output'], ensure_ascii=False, default=str)[:160]}`"
        lines.append(f"| {str(e['ts'])[5:16]} | {e['actor']} | {e['kind']} | {e['tool'] or ''} | {detail} |")
    lines += ["", "## Messages", ""]
    for m in d["messages"]:
        arrow = "→" if m["direction"] == "out" else "←"
        text = m["text"].replace("\n", " ")
        lines.append(f"- `{str(m['created_at'])[5:16]}` {arrow} **{m['party']}** ({m['channel']}): {text[:300]}")
    lines += ["", "## Doses", ""] + [f"- Day {x['day']}: {x['status']} (due {str(x['due_at'])[:16]})" for x in d["doses"]]
    return "\n".join(lines) + "\n"
