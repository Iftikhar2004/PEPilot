"""Fixed message templates. Every family-facing message comes from here, so the LLM never writes
medical text to patients. Urdu first, English below.
NOTE: have a native Urdu speaker proofread these before the demo."""

TEMPLATES: dict[str, dict[str, str]] = {
    # ---------------- family-facing ----------------
    "welcome": {
        "ur": "السلام علیکم۔ میں PEPilot ہوں، کتے کے کاٹنے کے بعد آپ کا ساتھی۔ کاٹ سے آخری ٹیکے تک۔ اپنے الفاظ میں یا وائس نوٹ میں بتائیں کیا ہوا۔",
        "en": "Assalam-o-Alaikum. I am PEPilot, your co-pilot after a dog bite, from the bite to the last vaccine. Tell me what happened, in your own words or as a voice note.",
    },
    "first_aid": {
        "ur": "ابھی یہ کریں: زخم کو صابن اور بہتے پانی سے 15 منٹ تک دھوئیں۔ زخم پر مرچ، نمک، تیل یا کوئی گھریلو ٹوٹکا نہ لگائیں۔ آج ہی ہسپتال جائیں — میں ایسا ہسپتال ڈھونڈ رہا ہوں جہاں ویکسین موجود ہو۔",
        "en": "DO THIS NOW: Wash the wound with soap and running water for 15 minutes. Do not apply chilli, salt, oil or any home remedy. Go to a health facility today. I am finding one that has the vaccine.",
    },
    "ask_location": {
        "ur": "نیچے دیے گئے بٹن سے اپنی لوکیشن بھیجیں 📍 (یا گاؤں / شہر کا نام لکھیں)۔",
        "en": "Please share your location with the button below 📍 (or type your village / town name).",
    },
    "ask_patient_age": {"ur": "جسے کتے نے کاٹا اس کی عمر کتنی ہے؟", "en": "How old is the person who was bitten?"},
    "ask_bite_site": {
        "ur": "جسم پر کہاں کاٹا ہے؟ (ہاتھ، ٹانگ، چہرہ، کوئی اور جگہ)",
        "en": "Where on the body is the bite? (hand, leg, face, other)",
    },
    "ask_bleeding": {"ur": "کیا زخم سے خون نکل رہا ہے؟ (ہاں / نہیں)", "en": "Is the wound bleeding? (yes / no)"},
    "ask_bite_time": {"ur": "کتے نے کب کاٹا؟", "en": "When did the bite happen?"},
    "ask_animal_status": {
        "ur": "کیا وہ آوارہ کتا تھا یا پالتو؟ کیا کتا ابھی زندہ ہے؟",
        "en": "Was it a stray dog or a pet? Is the dog still alive?",
    },
    "searching": {
        "ur": "میں قریبی ہسپتالوں سے پوچھ رہا ہوں کہ ان کے پاس ریبیز کی ویکسین ہے یا نہیں۔ چند منٹ انتظار کریں۔",
        "en": "I am asking nearby hospitals whether they have anti-rabies vaccine right now. Please wait a few minutes.",
    },
    "booked": {
        "ur": "✅ {place} نے تصدیق کی ہے کہ ریبیز کی ویکسین موجود ہے۔\nفاصلہ: {km} کلومیٹر (تقریباً {eta} منٹ)۔\nراستہ: {link}\nکاؤنٹر پر کیس نمبر {code} دکھائیں۔ انہیں آپ کے آنے کی اطلاع ہے۔",
        "en": "✅ {place} has CONFIRMED anti-rabies vaccine is available.\nDistance: {km} km (about {eta} min).\nDirections: {link}\nShow case number {code} at the counter. They know you are coming.",
    },
    "referral": {
        "ur": "ابھی کسی قریبی ہسپتال نے ویکسین کی تصدیق نہیں کی۔ براہِ کرم {place} جائیں ({km} کلومیٹر)۔\nراستہ: {link}\nPEPilot ٹیم کو اطلاع دے دی گئی ہے، وہ آپ کو کال کریں گے۔",
        "en": "No nearby facility has confirmed vaccine stock yet. Please go to {place} ({km} km).\nDirections: {link}\nA PEPilot team member has been alerted and will call you.",
    },
    "schedule": {
        "ur": "ڈاکٹر نے آپ کا ویکسین کورس طے کر دیا ہے۔ اگلی خوراکیں:\n{dates}\nمیں ہر خوراک سے ایک شام پہلے اور اسی دن صبح یاد دلاؤں گا۔",
        "en": "The doctor has set your vaccine course. Next doses:\n{dates}\nI will remind you the evening before and the morning of each dose.",
    },
    "reminder_eve": {
        "ur": "یاد دہانی: کل ({date}) {place} میں دن {day} کی ویکسین کی خوراک ہے۔ براہِ کرم ضرور جائیں۔",
        "en": "Reminder: tomorrow ({date}) is the Day {day} vaccine dose at {place}. Please don't miss it.",
    },
    "reminder_morning": {
        "ur": "آج {place} میں دن {day} کی ویکسین کی خوراک ہے۔ مکمل حفاظت کے لیے ہر خوراک ضروری ہے۔",
        "en": "Today is the Day {day} vaccine dose at {place}. Every dose is needed for full protection.",
    },
    "missed_ask": {
        "ur": "آج دن {day} کی ویکسین کی خوراک درج نہیں ہوئی۔ کیا مشکل پیش آئی؟ اپنے الفاظ میں یا وائس نوٹ میں جواب دیں۔",
        "en": "Today's Day {day} vaccine dose was not recorded. What stopped you? Reply in your own words or as a voice note.",
    },
    "rebooked": {
        "ur": "آپ کی دن {day} کی خوراک اب {date} کو {place} میں طے ہے۔",
        "en": "Your Day {day} dose is now booked for {date} at {place}.",
    },
    "help_coming": {
        "ur": "بتانے کا شکریہ۔ PEPilot ٹیم کا ایک رکن مدد کے لیے آپ سے رابطہ کرے گا۔",
        "en": "Thank you for telling us. A PEPilot team member will contact you to help.",
    },
    "medical_forward": {
        "ur": "میں طبی سوالات کا جواب نہیں دے سکتا۔ آپ کا سوال ڈاکٹر کو بھیج دیا گیا ہے، وہ جواب دیں گے۔ اگر مریض کی حالت زیادہ خراب لگے تو ابھی قریبی ایمرجنسی جائیں یا 1122 پر کال کریں۔",
        "en": "I cannot answer medical questions. I have sent your question to a doctor, who will reply. If the patient seems very unwell, go to the nearest emergency now or call 1122.",
    },
    "danger": {
        "ur": "⚠️ ابھی فوراً قریبی ہسپتال کی ایمرجنسی جائیں، یا ریسکیو 1122 پر کال کریں۔ انتظار نہ کریں۔ ہماری ٹیم کو اطلاع دے دی گئی ہے، وہ آپ کو کال کریں گے۔",
        "en": "⚠️ Go to the nearest hospital EMERGENCY now, or call Rescue 1122. Do not wait. Our team has been alerted and will call you.",
    },
    "dose_recorded": {"ur": "دن {day} کی خوراک درج ہو گئی ✔", "en": "Day {day} dose recorded ✔"},
    "course_complete": {
        "ur": "🎉 ویکسین کی تمام خوراکیں مکمل ہو گئیں۔ کورس مکمل کرنے پر شاباش۔",
        "en": "🎉 All vaccine doses are complete. Well done for finishing the course.",
    },
    "ack": {"ur": "موصول ہو گیا، شکریہ۔", "en": "Received, thank you."},
    "voice_failed": {
        "ur": "معذرت، وائس نوٹ سمجھ نہیں آیا۔ براہِ کرم مختصر پیغام لکھ دیں۔",
        "en": "Sorry, I could not understand the voice note. Please type a short message.",
    },
    # ---------------- facility-facing (English only) ----------------
    "facility_stock_check": {
        "en": "🩺 PEPilot stock check (DEMO)\nCase {code}: {who} with a dog bite, about {km} km from you.\nDo you have anti-rabies vaccine (ARV) available RIGHT NOW?",
    },
    "facility_not_needed": {"en": "Thank you. Case {code} has been placed at another facility. No action needed."},
    "facility_thanks": {"en": "Thank you, your answer for case {code} is recorded."},
    "facility_heads_up": {
        "en": "📋 Patient coming: case {code}\nAge: {age} · Bite: {site} · Bleeding: {bleeding}\nETA: about {eta} min.\nA clinician will record the treatment decision in PEPilot.",
    },
    "facility_bound": {"en": "This chat is now the stock contact for {place}. You will receive stock checks here."},
    # ---------------- internal ----------------
    "clinician_request": {"en": "🩺 Clinician decision needed: case {code} ({who}, {site} bite) is booked at {place}.\nDecide on your phone: {link}"},
    "hotspot_alert": {"en": "🐕 PEPilot One Health alert: {count} dog-bite cases within {km} km in {district} in the last {days} days.\nRecommended: dog vaccination and stray-dog management around {lat}, {lng}.\nMap: {link}"},
    "coordinator_alert": {"en": "🚨 PEPilot escalation, case {code}\nReason: {reason}\nSuggested action: {action}"},
}

FAMILY_TEMPLATES = {k for k, v in TEMPLATES.items() if "ur" in v}

# Templates the agent may send with send_template. Others are sent only by specific tools.
AGENT_SENDABLE = {"first_aid", "searching", "ack", "help_coming", "medical_forward", "danger", "voice_failed", "welcome"}

ASK_FIELD_TEMPLATES = {
    "location": "ask_location",
    "patient_age": "ask_patient_age",
    "bite_site": "ask_bite_site",
    "bleeding": "ask_bleeding",
    "bite_time": "ask_bite_time",
    "animal_status": "ask_animal_status",
}


def render(template_id: str, **params) -> str:
    t = TEMPLATES[template_id]
    parts = []
    if "ur" in t:
        parts.append(t["ur"].format(**params))
    parts.append(t["en"].format(**params))
    return "\n\n".join(parts)
