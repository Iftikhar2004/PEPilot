"""Pre-loaded SAMPLE cases (synthetic) so a fresh deployment shows every workflow state across Pakistan.
Render's free disk is wiped on each deploy; these load automatically when the database has no cases.
They are labelled 'Sample' in the UI and their trace says they were pre-loaded: live cases show the real
AI agent's decisions, sample cases do not pretend to."""
from datetime import timedelta

from sqlmodel import select

from ..core import clock
from ..core.database import get_session
from ..models import (AWAITING_CLINICIAN, COMPLETED, COURSE_ACTIVE, ESCALATED, REFERRED, AgentEvent, Case,
                      ClinicianDecision, Dose, Escalation, Facility, Message, StockRace, StockReply)
from .templates import render

FIRST = "Sample case pre-loaded for the demo (synthetic). Live cases show the AI agent's real decisions step by step."


def _fac(s, code: str) -> Facility:
    return s.exec(select(Facility).where(Facility.code == code)).first()


def _msg(s, case: Case, tid: str, direction: str = "out", text: str | None = None, at=None, **params):
    s.add(Message(case_id=case.id, party="family", direction=direction, channel="sim", chat_id=case.chat_id,
                  template_id=None if direction == "in" else tid, text=text or render(tid, **params), created_at=at or case.created_at))


def _event(s, case: Case, reason: str, at, kind="system", actor="system"):
    s.add(AgentEvent(case_id=case.id, ts=at, kind=kind, actor=actor, reason=reason))


def _race(s, case: Case, codes: list[str], answers: dict, at, status: str, round_no=1, fail=None):
    facs = [_fac(s, c) for c in codes]
    winner = next((f.id for f in facs if answers.get(f.code) == "yes"), None)
    race = StockRace(case_id=case.id, round=round_no, facility_ids=",".join(str(f.id) for f in facs), started_at=at,
                     deadline=at + timedelta(minutes=2), status=status, fail_reason=fail, winner_facility_id=winner)
    s.add(race)
    s.flush()
    for f in facs:
        if f.code in answers:
            s.add(StockReply(race_id=race.id, case_id=case.id, facility_id=f.id, answer=answers[f.code],
                             replied_at=at + timedelta(seconds=40)))
    return winner


def _course(s, case: Case, start, days: list[int], given: list[int], missed: dict | None = None, by="clinician (dashboard)"):
    s.add(ClinicianDecision(case_id=case.id, category="III", rig_given=True, regimen_id="who_id_1wk", dose1_given=True,
                            decided_by=by, decided_at=start))
    day0 = start.replace(hour=9, minute=0, second=0)
    for d in days:
        due = day0 + timedelta(days=d)
        status = "given" if d in given else "missed" if missed and d in missed else "scheduled"
        s.add(Dose(case_id=case.id, day_number=d, due_at=due, status=status, given_at=due if status == "given" else None,
                   eve_sent=True, morning_sent=d in given, missed_reason=(missed or {}).get(d)))
    _event(s, case, "CLINICIAN decided: Category III, RIG given, regimen WHO 1-week intradermal (days 0, 3, 7), dose 1 given",
           start, kind="human", actor="human")


def _case(s, n: int, district: str, lat: float, lng: float, age: int, site: str, ago: timedelta, status: str,
          report: str, **extra) -> Case:
    now = clock.now()
    c = Case(status=status, channel="sim", chat_id=f"sample-{n}", patient_age=age, bite_site=site, bleeding=extra.get("bleeding", True),
             bite_time_text=extra.get("bite_time", "just now"), animal_status=extra.get("animal", "stray_unknown"),
             location_text=district, lat=lat, lng=lng, first_aid_sent=True, created_at=now - ago, races_count=extra.get("races", 1))
    s.add(c)
    s.flush()
    _msg(s, c, "", direction="in", text=report, at=c.created_at)
    _msg(s, c, "first_aid", at=c.created_at)
    _event(s, c, FIRST, c.created_at)
    return c


def _book(s, c: Case, code: str, minutes_after: int = 3):
    f = _fac(s, code)
    c.assigned_facility_id, c.booked_at = f.id, c.created_at + timedelta(minutes=minutes_after)
    c.stock_confirmed_at, c.eta_min = c.created_at + timedelta(minutes=minutes_after - 1), 18
    _msg(s, c, "booked", at=c.booked_at, place=f.name, km=8.4, eta=18, code=c.code,
         link=f"https://www.google.com/maps/dir/?api=1&origin={c.lat},{c.lng}&destination={f.lat},{f.lng}")


def seed_samples() -> int:
    with get_session() as s:
        if s.exec(select(Case).where(Case.chat_id.like("sample-%"))).first() or s.exec(select(Case)).first():
            return 0
        now = clock.now()

        # 1. Karachi: full course completed
        c = _case(s, 1, "Karachi", 24.878, 67.025, 7, "hand", timedelta(days=9), COMPLETED,
                  "Karachi, mere 7 saal ke bete ko gali ke kutte ne haath pe kaata hai")
        _race(s, c, ["KHI1", "KHI2", "KHI3"], {"KHI2": "no", "KHI1": "yes"}, c.created_at + timedelta(seconds=8), "won")
        _book(s, c, "KHI1")
        _course(s, c, c.created_at, [0, 3, 7], [0, 3, 7])
        _msg(s, c, "course_complete", at=now - timedelta(days=2))

        # 2-5. Lahore cluster: four bites close together in a week (hotspot), one with a missed dose
        lahore = [(31.512, 74.344, 9, "leg", 6), (31.519, 74.352, 34, "hand", 4), (31.506, 74.349, 12, "face", 2), (31.515, 74.339, 5, "leg", 1)]
        for i, (la, lo, age, site, days) in enumerate(lahore, start=2):
            status = COURSE_ACTIVE
            c = _case(s, i, "Lahore", la, lo, age, site, timedelta(days=days, hours=2), status,
                      f"Lahore, {age} saal, kutte ne {'taang' if site == 'leg' else 'haath' if site == 'hand' else 'chehre'} pe kaata")
            _race(s, c, ["LHE1", "LHE2", "LHE3"], {"LHE3": "no", "LHE2": "yes"} if i % 2 else {"LHE1": "yes"},
                  c.created_at + timedelta(seconds=6), "won")
            _book(s, c, "LHE2" if i % 2 else "LHE1")
            if i == 2:
                _course(s, c, c.created_at, [0, 3, 7], [0], missed={3: "money"})
                s.add(Message(case_id=c.id, party="family", direction="out", channel="sim", chat_id=c.chat_id,
                              template_id="missed_ask", text=render("missed_ask", day=3), created_at=now - timedelta(days=2, hours=3)))
                s.add(Message(case_id=c.id, party="family", direction="in", channel="sim", chat_id=c.chat_id,
                              text="rickshaw ke paise nahi the", created_at=now - timedelta(days=2, hours=2)))
                s.add(Escalation(case_id=c.id, reason_code="money", created_at=now - timedelta(days=2, hours=2),
                                 suggested_action="Family missed Day 3 because they could not pay the rickshaw fare. Arrange fare support or a Lady Health Worker visit before the new date."))
            else:
                _course(s, c, c.created_at, [0, 3, 7], [d for d in (0, 3, 7) if d <= days])

        # 6. Peshawar: vaccine confirmed, waiting for the clinician (try 'Approve on phone')
        c = _case(s, 6, "Peshawar", 34.031, 71.541, 11, "leg", timedelta(minutes=25), AWAITING_CLINICIAN,
                  "Peshawar, 11 kalan halak ta spi khula lagawale da, wina raazi", bite_time="30 minutes ago")
        _race(s, c, ["PEW1", "PEW2", "PEW3"], {"PEW1": "yes"}, c.created_at + timedelta(seconds=5), "won")
        _book(s, c, "PEW1")

        # 7. Quetta: two rounds with no stock, referred to the regional rabies clinic
        c = _case(s, 7, "Quetta", 30.205, 66.990, 26, "arm", timedelta(hours=3), REFERRED,
                  "Quetta, mere bhai ko kutte ne bazu pe kaata", races=2, bleeding=False)
        _race(s, c, ["UET1", "UET2", "UET3"], {"UET1": "no", "UET2": "no", "UET3": "no"}, c.created_at + timedelta(seconds=7),
              "failed", fail="all facilities said NO")
        _race(s, c, ["SBI1", "SBI2"], {"SBI1": "no"}, c.created_at + timedelta(minutes=3), "failed", round_no=2,
              fail="timeout: not every facility replied")
        ref = _fac(s, "R-UET")
        c.assigned_facility_id = ref.id
        _msg(s, c, "referral", at=c.created_at + timedelta(minutes=6), place=ref.name, km=4.1,
             link=f"https://www.google.com/maps/dir/?api=1&origin={c.lat},{c.lng}&destination={ref.lat},{ref.lng}")
        s.add(Escalation(case_id=c.id, reason_code="no_stock", created_at=c.created_at + timedelta(minutes=6),
                         suggested_action="No facility confirmed ARV after 2 rounds. Family sent to the Quetta rabies clinic. Call the family to arrange transport and confirm stock there."))

        # 8. Hyderabad: danger sign reported, emergency + human
        c = _case(s, 8, "Hyderabad", 25.402, 68.360, 6, "face", timedelta(hours=20), ESCALATED,
                  "Hyderabad, bachay ko pani se dar lag raha hai, 3 hafte pehle kutte ne kaata tha", bite_time="3 weeks ago")
        c.prev_status = "TRIAGING"
        _msg(s, c, "danger", at=c.created_at + timedelta(seconds=2))
        s.add(Escalation(case_id=c.id, reason_code="danger_sign", created_at=c.created_at + timedelta(seconds=2),
                         suggested_action="Family reported fear of water. Call the family NOW and direct them to emergency care.", status="resolved"))
        _event(s, c, "DANGER SIGN detected ('pani se dar') → fixed emergency message + human, LLM skipped", c.created_at, kind="guard")

        # 9. Multan: course on track
        c = _case(s, 9, "Multan", 30.170, 71.510, 45, "foot", timedelta(days=3, hours=1), COURSE_ACTIVE,
                  "Multan, 45 saal, pair pe kutte ne kaata")
        _race(s, c, ["MUX1", "MUX2", "MUX3"], {"MUX1": "yes"}, c.created_at + timedelta(seconds=9), "won")
        _book(s, c, "MUX1")
        _course(s, c, c.created_at, [0, 3, 7], [0, 3], by="clinician (phone link)")

        s.commit()
        return 9
