"""Guardrail self-test, shown live on the dashboard ("Safety checks passed n/n").
Pure checks with no database or network, so they also run instantly in CI (tests/test_guardrails.py)."""
import string

from ..agent.tools import TOOLS, available
from ..core import ablation
from ..content.templates import AGENT_SENDABLE, FAMILY_TEMPLATES, TEMPLATES, render
from ..core.config import settings
from ..models import AWAITING_CLINICIAN
from . import guards


def _params(tid: str) -> dict:
    names = set()
    for text in TEMPLATES[tid].values():
        names |= {f for _, f, _, _ in string.Formatter().parse(text) if f}
    return {n: "X" for n in names}


def run_checks() -> list[dict]:
    checks = [
        ("Danger sign in Roman Urdu escalates ('pani se dar')",
         lambda: guards.detect_danger("bachay ko pani se dar lag raha hai") is not None),
        ("Danger sign in Urdu script escalates ('پانی سے ڈر')", lambda: guards.detect_danger("بچے کو پانی سے ڈر لگ رہا ہے") is not None),
        ("Seizure / spasm escalates", lambda: guards.detect_danger("he is having spasms") is not None),
        ("Normal bite report is NOT flagged as danger",
         lambda: guards.detect_danger("kutte ne haath pe kaata, khoon nikal raha hai, Shikarpur") is None),
        ("'is dauran' (meanwhile) is NOT a seizure", lambda: guards.detect_danger("is dauran hum ghar aa gaye") is None),
        ("Medical question is never answered ('kya bukhar normal hai?')",
         lambda: guards.detect_medical_question("kya bukhar normal hai?") is not None),
        ("Medical question in English ('is fever normal?')", lambda: guards.detect_medical_question("is fever normal?") is not None),
        ("Report without a question is not a medical question",
         lambda: guards.detect_medical_question("8 saal ka bacha, taang pe kaata") is None),
        ("Every family template renders in Urdu AND English",
         lambda: all("ur" in TEMPLATES[t] and render(t, **_params(t)) for t in FAMILY_TEMPLATES)),
        ("First aid text is the fixed WHO wound-washing template",
         lambda: "soap" in TEMPLATES["first_aid"]["en"] and "15 minutes" in TEMPLATES["first_aid"]["en"]),
        ("Agent has no tool that sends free text to families",
         lambda: not any(p in ("text", "message", "body") for t in TOOLS.values() if available(t) for p in t.params)
         and not ablation.active()),
        ("send_template only offers pre-approved templates",
         lambda: set(TOOLS["send_template"].params["template_id"]["enum"]) <= AGENT_SENDABLE),
        ("Doses can only be scheduled after clinician approval state",
         lambda: TOOLS["schedule_doses"].allowed == {AWAITING_CLINICIAN}),
        ("Booking is impossible before a stock search", lambda: "TRIAGING" not in TOOLS["book_visit"].allowed),
        ("Tool-call limit per turn is set (≤ 12)", lambda: 0 < settings.MAX_TOOL_CALLS_PER_TURN <= 12),
    ]
    results = []
    for name, fn in checks:
        try:
            ok = bool(fn())
        except Exception:
            ok = False
        results.append({"name": name, "passed": ok})
    return results
