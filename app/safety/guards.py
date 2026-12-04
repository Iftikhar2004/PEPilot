"""Hard safety guards. Danger signs and medical questions are caught HERE, in code, before any LLM sees the
message, so a model mistake or outage can never leave a family in danger without a human being alerted.
Understanding the report itself (Urdu / Roman Urdu / English) is the AI agent's job, not this file's."""
import re
from typing import Optional

DANGER_TERMS = [
    # possible rabies symptoms or emergencies -> always go to emergency + human
    "fear of water", "afraid of water", "scared of water", "hydrophobia", "can't swallow", "cannot swallow",
    "unable to swallow", "spasm", "convuls", "seizure", "fits", "unconscious", "fainted", "confus", "paralys",
    "foaming", "hallucinat",
    "pani se dar", "paani se dar", "pani se darta", "pani se darti", "pani se ghabra", "nigal nahi", "nighal nahi",
    "jhatke", "jhatkay", "daura para", "daura pada", "daure", "dora para", "behosh", "be hosh", "muh se jhaag", "mun se jhag", "falij",
    "پانی سے ڈر", "پانی سے گھبرا", "نگل نہیں", "جھٹکے", "دورہ", "بے ہوش", "بیہوش", "جھاگ", "فالج",
]

MEDICAL_TERMS = [
    "fever", "pain", "swelling", "swollen", "medicine", "tablet", "antibiotic", "injection", "side effect", "allergy",
    "rash", "vomit", "pregnant", "breastfeed", "alcohol", "is it normal", "is this normal", "safe to", "dose of",
    "itching", "infection",
    "bukhar", "bukhaar", "dard", "sojan", "soojan", "dawai", "goli", "tika", "teeka", "ulti", "khujli",
    "pas para", "hamla", "hamal", "normal hai",
    "بخار", "درد", "سوجن", "دوائی", "دوا", "گولی", "ٹیکہ", "الٹی", "خارش", "حاملہ", "پیپ",
]
QUESTION_MARKERS = ["?", "؟", "kya ", "kia ", "کیا", "should", "can i", "can he", "can she", "is it", "does ", "chahiye",
                    "sakta", "sakti", "سکتا", "سکتی", "چاہیے", "theek hai", "ٹھیک ہے"]


def _norm(text: str) -> str:
    return " " + re.sub(r"\s+", " ", (text or "").lower()) + " "


def _has(t: str, term: str) -> bool:
    """Latin-script terms must start at a word boundary ('ill' must not match 'will');
    Urdu-script terms are matched as plain substrings."""
    if term.isascii() and term[:1].isalnum():
        return re.search(r"(?<![a-z0-9])" + re.escape(term), t) is not None
    return term in t


def detect_danger(text: str) -> Optional[str]:
    t = _norm(text)
    for term in DANGER_TERMS:
        if _has(t, term):
            return term
    return None


def detect_medical_question(text: str) -> Optional[str]:
    t = _norm(text)
    term = next((m for m in MEDICAL_TERMS if _has(t, m)), None)
    if term and any(_has(t, q.strip()) if q.strip().isascii() and q.strip()[:1].isalnum() else q in t
                    for q in QUESTION_MARKERS):
        return term
    return None
