# PEPilot run log: case PEP-0010

> Demo data: facilities, patients and stock are synthetic.

- Final status: **COURSE_ACTIVE**
- Patient: age 8, bite site leg, bleeding True
- Facility: Demo DHQ Hospital Shikarpur (synthetic)
- Clinician decision: {"category": "III", "rig_given": true, "regimen": "WHO 1-week intradermal (days 0, 3, 7)", "decided_at": "2026-12-05 06:27:12"}

## Agent trace

| time | actor | kind | tool | reason / detail |
|---|---|---|---|---|
| 12-05 06:26 | system | system |  | new case PEP-0010 opened (web) |
| 12-05 06:26 | system | trigger |  | family said: Shikarpur. Mere 8 saal ke bete ko awara kutte ne taang pe kaata, khoon nikal raha hai |
| 12-05 06:26 | system | guard |  | safety protocol: WHO wound-washing first aid goes out instantly, before any AI step |
| 12-05 06:26 | system | tool | send_template | first aid cannot wait for the AI → `{"sent": "first_aid"}` |
| 12-05 06:26 | llm | tool | record_report | Record initial family report details → `{"updated": ["patient_age", "bite_site", "bleeding", "animal_status", "location"], "missing": ["bite_time"], "has_location": true, "next": "location known: call` |
| 12-05 06:26 | llm | tool | find_facilities | Locate nearby facilities with vaccine stock after receiving location → `{"radius_km": 25, "candidates": [{"facility_id": 4, "code": "D", "name": "Demo DHQ Hospital Shikarpur (synthetic)", "type": "DHQ", "road_km": 0.8, "offers_rig":` |
| 12-05 06:26 | llm | tool | ask_missing | Need bite time to complete report → `{"asked": ["bite_time"]}` |
| 12-05 06:26 | llm | tool | start_stock_race | Check vaccine stock at nearest facilities → `{"race_id": 10, "round": 1, "asked": ["D", "C"], "timeout_sec": 120, "family_told_searching": true}` |
| 12-05 06:26 | llm | tool | wait | Waiting for stock race responses → `{"ok": true}` |
| 12-05 06:26 | human | human |  | Facility D answered YES in race #1 |
| 12-05 06:26 | system | trigger |  | facility D confirmed vaccine stock |
| 12-05 06:26 | llm | tool | book_visit | Stock confirmed, booking visit for first dose → `{"booked": "D", "road_km": 0.8, "eta_min": 7}` |
| 12-05 06:26 | system | system |  | state BOOKED → AWAITING_CLINICIAN |
| 12-05 06:26 | llm | tool | request_clinician_decision | Need clinician to decide bite category, RIG, regimen → `{"status": "waiting for clinician", "approval_link_sent_to_phone": false}` |
| 12-05 06:26 | llm | tool | wait | Awaiting clinician decision to schedule doses → `{"ok": true}` |
| 12-05 06:27 | human | human |  | CLINICIAN decided: Category III, RIG given, regimen WHO 1-week intradermal (days 0, 3, 7), dose 1 given |
| 12-05 06:27 | system | trigger |  | clinician recorded the treatment decision |
| 12-05 06:27 | system | system |  | state AWAITING_CLINICIAN → COURSE_ACTIVE |
| 12-05 06:27 | llm | tool | schedule_doses | Clinician decided regimen, schedule vaccine doses for patient → `{"regimen": "WHO 1-week intradermal (days 0, 3, 7)", "doses": [{"day": 0, "date": "Sat 05 Dec", "status": "given"}, {"day": 3, "date": "Tue 08 Dec", "status": "` |
| 12-05 06:27 | llm | plan |  | We have scheduled the WHO 1‑week intradermal rabies vaccine regimen for the patient at facility D (the confirmed stock holder). The first dose will be given today, with the second dose on day 3 and the third dose on day 7.   We’ll now monitor for any updates or missed doses.   **Next step:** wait for the family’s response or any further actions.   ---   **Reason:** All doses have been scheduled according to the clinician’s decision. |

## Messages

- `12-05 06:26` ← **family** (web): Shikarpur. Mere 8 saal ke bete ko awara kutte ne taang pe kaata, khoon nikal raha hai
- `12-05 06:26` → **family** (web): ابھی یہ کریں: زخم کو صابن اور بہتے پانی سے 15 منٹ تک دھوئیں۔ زخم پر مرچ، نمک، تیل یا کوئی گھریلو ٹوٹکا نہ لگائیں۔ آج ہی ہسپتال جائیں — میں ایسا ہسپتال ڈھونڈ رہا ہوں جہاں ویکسین موجود ہو۔  DO THIS NOW: Wash the wound with soap and running water for 15 minutes. Do not apply chilli, salt, oil or any ho
- `12-05 06:26` → **family** (web): کتے نے کب کاٹا؟  When did the bite happen?
- `12-05 06:26` → **family** (web): میں قریبی ہسپتالوں سے پوچھ رہا ہوں کہ ان کے پاس ریبیز کی ویکسین ہے یا نہیں۔ چند منٹ انتظار کریں۔  I am asking nearby hospitals whether they have anti-rabies vaccine right now. Please wait a few minutes.
- `12-05 06:26` ← **facility** (web): D: ✅ ARV available
- `12-05 06:26` → **family** (web): ✅ Demo DHQ Hospital Shikarpur (synthetic) نے تصدیق کی ہے کہ ریبیز کی ویکسین موجود ہے۔ فاصلہ: 0.8 کلومیٹر (تقریباً 7 منٹ)۔ راستہ: https://www.google.com/maps/dir/?api=1&origin=27.955,68.638&destination=27.96,68.64 کاؤنٹر پر کیس نمبر PEP-0010 دکھائیں۔ انہیں آپ کے آنے کی اطلاع ہے۔  ✅ Demo DHQ Hospital 
- `12-05 06:27` → **family** (web): ڈاکٹر نے آپ کا ویکسین کورس طے کر دیا ہے۔ اگلی خوراکیں: • Day 3: Tue 08 Dec • Day 7: Sat 12 Dec میں ہر خوراک سے ایک شام پہلے اور اسی دن صبح یاد دلاؤں گا۔  The doctor has set your vaccine course. Next doses: • Day 3: Tue 08 Dec • Day 7: Sat 12 Dec I will remind you the evening before and the morning o

## Doses

- Day 0: given (due 2026-12-05 09:00)
- Day 3: scheduled (due 2026-12-08 09:00)
- Day 7: scheduled (due 2026-12-12 09:00)
