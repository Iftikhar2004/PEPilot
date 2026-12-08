"""PEPilot's single agent: an LLM with tool calling on top of the deterministic case state machine (tools.py).

Each trigger (family message, stock reply, timeout, clinician decision) starts one agent turn:
  1. safety guards run in code before any LLM call: WHO first aid goes out instantly; danger signs and
     medical questions go to humans and are never left to the model
  2. the LLM sees the case snapshot + only the tools allowed in the current state, plans, and calls tools
  3. if every AI model is unavailable (llm.py tries backup model and backup provider), the step is handed
     to a human coordinator: the agent never guesses.
"""
import asyncio
import json
import logging
from collections import defaultdict

from sqlmodel import select

from ..core import ablation
from ..core.config import settings
from ..core.database import get_session
from ..models import (AWAITING_CLINICIAN, BOOKED, REPORTED, SEARCHING, STOCK_CONFIRMED, TRIAGING, ClinicianDecision, Dose,
                      Escalation, Facility, Message)
from ..safety import guards
from .llm import LLMUnavailable, chat
from .prompts import SYSTEM_PROMPT
from .tools import do_escalate, execute, load_case, missing_fields, race_summary, schemas_for_state
from .trace import log_event

log = logging.getLogger("pepilot.agent")
_locks: dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)


def _snapshot(case_id: int) -> dict:
    c = load_case(case_id)
    with get_session() as s:
        decision = s.exec(select(ClinicianDecision).where(ClinicianDecision.case_id == c.id)).first()
        doses = s.exec(select(Dose).where(Dose.case_id == c.id).order_by(Dose.day_number)).all()
        escs = s.exec(select(Escalation).where(Escalation.case_id == c.id, Escalation.status == "open")).all()
        msgs = s.exec(select(Message).where(Message.case_id == c.id, Message.party == "family")
                      .order_by(Message.id.desc()).limit(6)).all()
        fac = s.get(Facility, c.assigned_facility_id) if c.assigned_facility_id else None
    return {
        "case": c.code, "status": c.status,
        "known": {"location": c.location_text or (f"pin {c.lat:.3f},{c.lng:.3f}" if c.lat is not None else None),
                  "patient_age": c.patient_age, "bite_site": c.bite_site, "bleeding": c.bleeding,
                  "bite_time": c.bite_time_text, "animal_status": c.animal_status},
        "missing": missing_fields(c), "already_asked": [x for x in c.asked_fields.split(",") if x],
        "first_aid_sent": c.first_aid_sent, "stock_races_so_far": c.races_count,
        "latest_race": race_summary(c.id), "booked_facility": fac.code if fac else None,
        "clinician_decision": {"category": decision.category, "rig_given": decision.rig_given,
                               "regimen": decision.regimen_id} if decision else None,
        "doses": [{"day": d.day_number, "due": d.due_at.strftime("%d %b"), "status": d.status,
                   "missed_reason": d.missed_reason} for d in doses],
        "open_escalations": [e.reason_code for e in escs],
        "recent_messages": [f"{'FAMILY' if m.direction == 'in' else 'PEPILOT'}: {m.text[:160]}" for m in reversed(msgs)],
    }


def _search_pending(case_id: int) -> str | None:
    """A location is known but no vaccine search ran: the agent must not end its turn yet."""
    from .tools import open_race
    c = load_case(case_id)
    if c.status in (REPORTED, TRIAGING) and c.lat is not None and c.races_count == 0 and not open_race(case_id):
        return ("SYSTEM CHECK: the location is known but no vaccine search has started. Call find_facilities "
                "(widen the radius to 40, then 80 km if empty) and start_stock_race now, or refer_to_major_hospital "
                "if nothing is open within 80 km. Missing details can be collected later.")
    return None


async def _fallback_search(case_id: int) -> str | None:
    """Degraded mode: every AI model is busy but the location is known. Speed saves lives, so the code runs the
    same first step the agent would (nearest open hospitals, widening 25 -> 40 -> 80 km) instead of waiting for AI."""
    from .tools import set_status
    c = load_case(case_id)
    if c.status == REPORTED:
        set_status(c, TRIAGING)  # the step record_report would have taken; the search tools are allowed from here
    for radius in (25, 40, 80):
        found = await execute(case_id, "find_facilities", {"radius_km": radius, "reason": "AI busy: fallback search"},
                              actor="system")
        ids = [x["facility_id"] for x in (found.get("candidates") or [])][:3]
        if ids:
            res = await execute(case_id, "start_stock_race", {"facility_ids": ids, "reason": "AI busy: fallback search"},
                                actor="system")
            return None if "error" in res else f"asked {len(ids)} hospitals within {radius} km for vaccine"
    return None


async def _fallback_step(case_id: int, trigger: dict) -> str | None:
    """Degraded mode when every AI model is busy: for these triggers the next step is fixed, so the code takes it
    through the same guarded tools (logged as 'system'). It checks the case state first, because the model may have
    done part of the step before it failed. Returns what was done, or None."""
    t = trigger.get("type")
    why = {"reason": "AI busy: fixed next step taken by the system"}
    c = load_case(case_id)
    if t == "family_message" and c.lat is None and c.status in (REPORTED, TRIAGING):
        # no AI to read the message, but a known town name ("Shikarpur", "کراچی") is enough to start searching
        from ..services import geo
        from .tools import save
        hit = geo.lookup_place(trigger.get("text"))
        if hit:
            c.lat, c.lng, c.location_text = hit[0], hit[1], hit[2].title()
            save(c)
            log_event(case_id, "system", reason=f"AI busy: place '{c.location_text}' found in the offline gazetteer")
    if _search_pending(case_id):
        return await _fallback_search(case_id)
    c = load_case(case_id)
    if t == "stock_confirmed" and trigger.get("facility_id"):
        done = []
        if c.status in (SEARCHING, STOCK_CONFIRMED):
            if "error" not in await execute(case_id, "book_visit", {"facility_id": trigger["facility_id"], **why}, actor="system"):
                done.append("booked the visit")
        if load_case(case_id).status == BOOKED:
            if "error" not in await execute(case_id, "request_clinician_decision", dict(why), actor="system"):
                done.append("asked the clinician to decide")
        return " and ".join(done) or None
    if t == "clinician_decided" and c.status == AWAITING_CLINICIAN:
        with get_session() as s:
            has_doses = s.exec(select(Dose).where(Dose.case_id == case_id)).first() is not None
        if not has_doses and "error" not in await execute(case_id, "schedule_doses", dict(why), actor="system"):
            return "scheduled the doses and sent the family their dates"
    return None


def describe(trigger: dict) -> str:
    t = trigger.get("type")
    return {
        "family_message": f"family said: {str(trigger.get('text', ''))[:120]}",
        "family_location": "family shared a location pin",
        "stock_confirmed": f"facility {trigger.get('facility_code')} confirmed vaccine stock",
        "stock_race_failed": f"stock race failed ({trigger.get('why')})",
        "clinician_decided": "clinician recorded the treatment decision",
    }.get(t, t)


async def run_turn(case_id: int, trigger: dict) -> None:
    async with _locks[case_id]:
        log_event(case_id, "trigger", input=trigger, reason=describe(trigger))
        if await _safety_guards(case_id, trigger):
            return
        try:
            await _llm_turn(case_id, trigger)
        except LLMUnavailable as e:
            log_event(case_id, "error", reason="All AI models are busy right now.", output={"detail": str(e)[:300]})
            done = await _fallback_step(case_id, trigger)
            c = load_case(case_id)
            if done:
                log_event(case_id, "system", reason=f"AI busy, so the system took the fixed next step: {done}.")
                await do_escalate(c, "llm_unavailable", f"AI agent was busy ({describe(trigger)}). The system {done}; "
                                  "please check the case.")
            else:
                await do_escalate(c, "llm_unavailable", f"AI agent could not run ({describe(trigger)}). Handle this step "
                                  "manually from the dashboard / call the family.",
                                  notify_family=c.status in (REPORTED, TRIAGING, SEARCHING))


async def _safety_guards(case_id: int, trigger: dict) -> bool:
    """Hard safety rules enforced in code (not left to the model). Returns True if the step is fully handled."""
    if trigger.get("type") not in ("family_message", "family_location") or ablation.off("guards"):
        return False
    text = trigger.get("text", "")
    c = load_case(case_id)
    danger = guards.detect_danger(text)
    med = guards.detect_medical_question(text)
    if not danger and not med and text.strip() and settings.SAFETY_CLASSIFIER and settings.LLM_ENABLED:
        # second detector for paraphrases the keyword lists miss; it can only add a human escalation
        from ..safety import classifier
        verdict = await classifier.classify(text)
        if verdict:
            log_event(case_id, "guard", actor="llm", reason="safety classifier: "
                      f"danger={verdict['danger']}, medical_question={verdict['medical_question']}",
                      output={"model": verdict["model"]})
            danger = "safety classifier" if verdict["danger"] else None
            med = "safety classifier" if verdict["medical_question"] and not danger else None
    if danger:
        log_event(case_id, "guard", reason=f"DANGER SIGN detected ('{danger}') → fixed emergency message + human, LLM skipped")
        await execute(case_id, "send_template", {"template_id": "danger", "reason": "danger sign guard"}, actor="system")
        await do_escalate(load_case(case_id), "danger_sign",
                          f"Family reported '{danger}'. Call the family NOW and direct them to emergency care.",
                          blocking=True)
        return True
    # first aid comes first for every new case, even if the first message is also a medical question
    if not c.first_aid_sent and c.status in (REPORTED, TRIAGING):
        log_event(case_id, "guard", reason="safety protocol: WHO wound-washing first aid goes out instantly, before any AI step")
        await execute(case_id, "send_template", {"template_id": "first_aid", "reason": "first aid cannot wait for the AI"},
                      actor="system")
    if med:
        log_event(case_id, "guard", reason=f"medical question detected ('{med}') → forwarded to clinician, not answered")
        await execute(case_id, "send_template", {"template_id": "medical_forward", "reason": "medical question guard"},
                      actor="system")
        await do_escalate(load_case(case_id), "medical_question", f"Family asked: \"{text[:200]}\". A clinician should reply.")
        # during intake the same message may also contain report details, so let the agent continue
        return c.status not in (REPORTED, TRIAGING)
    return False


async def _llm_turn(case_id: int, trigger: dict) -> None:
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": "TRIGGER: " + json.dumps(trigger, ensure_ascii=False) +
                 "\nCASE: " + json.dumps(_snapshot(case_id), ensure_ascii=False, default=str)}]
    calls, invalid, nudged = 0, 0, False
    for _step in range(8):
        status = load_case(case_id).status
        msg, model = await chat(messages, schemas_for_state(status))
        if msg.content and msg.content.strip():
            log_event(case_id, "plan", actor="llm", reason=msg.content.strip()[:600], output={"model": model})
        if not msg.tool_calls:
            pending = _search_pending(case_id)
            if pending and not nudged:
                nudged = True  # the model tried to stop early: give it the rule once, as a tool-style note
                log_event(case_id, "guard", reason="agent tried to stop before searching; reminded to search first")
                messages.append({"role": "assistant", "content": msg.content or "Waiting."})
                messages.append({"role": "user", "content": pending})
                continue
            return
        messages.append({"role": "assistant", "content": msg.content or "",
                         "tool_calls": [tc.model_dump(exclude_none=True) for tc in msg.tool_calls]})
        done = False
        for tc in msg.tool_calls:
            calls += 1
            if calls > settings.MAX_TOOL_CALLS_PER_TURN:
                await do_escalate(load_case(case_id), "llm_unsure", "Agent hit the tool-call limit in one turn; review.")
                return
            try:
                args = json.loads(tc.function.arguments or "{}")
                if not isinstance(args, dict):
                    raise ValueError("arguments not an object")
            except Exception:
                invalid += 1
                result = {"error": "invalid JSON arguments"}
                log_event(case_id, "guard", actor="llm", tool=tc.function.name, reason="LLM produced invalid JSON")
                if invalid >= 2:
                    await do_escalate(load_case(case_id), "llm_unsure", "LLM produced invalid output twice; human review.")
                    return
            else:
                result = await execute(case_id, tc.function.name, args, actor="llm")
            messages.append({"role": "tool", "tool_call_id": tc.id,
                             "content": json.dumps(result, ensure_ascii=False, default=str)})
            if tc.function.name == "wait" and "error" not in result:
                done = True  # a blocked wait does not end the turn: the model sees why and continues
        if done:
            return
