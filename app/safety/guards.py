"""Deterministic safety guards and rule-based understanding (works with no LLM at all).
Danger signs and medical questions are caught HERE, in code, before any LLM sees the message."""
import re
from typing import Optional

from ..services import geo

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


# ---------------------------------------------------------------- rule-based extraction (LLM-free fallback)
SITES = {
    "hand": ["hand", "finger", "haath", "hath", "ungli", "ہاتھ", "انگلی"],
    "arm": ["arm", "bazu", "baazu", "بازو"],
    "leg": ["leg", "knee", "thigh", "taang", "tang", "ghutna", "ران", "ٹانگ", "گھٹنا", "پنڈلی"],
    "foot": ["foot", "feet", "paon", "pair", "پاؤں", "پیر"],
    "face": ["face", "cheek", "lip", "nose", "chehra", "chehre", "munh", "naak", "چہرہ", "چہرے", "منہ", "ناک", "ہونٹ"],
    "head": ["head", "sar ", "سر"],
    "neck": ["neck", "gardan", "گردن"],
}


def rule_extract(text: str) -> dict:
    t = _norm(text)
    out: dict = {}
    m = re.search(r"(\d{1,3})\s*(?:-|\s)?\s*(?:sal|saal|years?|yrs?|yr|y/o|year old|برس|سال)", t)
    if m:
        out["patient_age"] = int(m.group(1))
    for site, words in SITES.items():
        if any(_has(t, w) for w in words):
            out["bite_site"] = site
            break
    if any(_has(t, w) for w in ["no blood", "not bleeding", "khoon nahi", "khoon nhi", "خون نہیں"]):
        out["bleeding"] = False
    elif any(_has(t, w) for w in ["blood", "bleed", "khoon", "khun", "خون"]):
        out["bleeding"] = True
    stray = any(_has(t, w) for w in ["stray", "awara", "aawara", "آوارہ", "gali ka", "گلی کا"])
    pet = any(_has(t, w) for w in ["pet ", "paltu", "palto", "پالتو", "apna kutta"])
    if stray or pet:
        out["animal_status"] = ("stray" if stray else "pet") + "_unknown"
    tm = re.search(r"(\d{1,2})\s*(?:min|minute|minat|منٹ|ghante|ghanta|hour|hours|گھنٹے|گھنٹہ)", t)
    if tm:
        out["bite_time"] = tm.group(0).strip()
    elif any(_has(t, w) for w in ["abhi", "just now", "right now", "ابھی", "thori der"]):
        out["bite_time"] = "just now"
    hit = geo.lookup_place(text)
    if hit:
        out["location_text"] = hit[2]
    return out


def rule_classify_reply(text: str) -> str:
    t = _norm(text)
    if detect_medical_question(text):
        return "medical_question"
    rules = [
        ("money", ["money", "paise", "paisay", "pesa", "kiraya", "kiraya nahi", "afford", "پیسے", "کرایہ", "pese"]),
        ("transport", ["rickshaw", "transport", "bus ", "van ", "door ", "far ", "sawari", "سواری", "رکشہ", "دور", "gari"]),
        ("forgot", ["forgot", "bhool", "bhul", "yaad nahi", "بھول", "یاد نہیں"]),
        ("fear", ["scared", "afraid", "dar lagta", "darr", "ڈر لگ", "ڈرتا", "ڈرتی"]),
        ("child_unwell", ["sick", "ill ", "bemar", "beemar", "بیمار", "tabiyat", "طبیعت"]),
        ("dose_taken", ["already", "lag gaya", "lag gya", "laga liya", "لگ گیا", "لگوا لیا", "got the dose"]),
    ]
    for cat, words in rules:
        if any(_has(t, w) for w in words):
            return cat
    return "other"
