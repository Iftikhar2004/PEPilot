"""Simulated clock. Everything time-based (reminders, timeouts, missed doses) reads clock.now(),
so the demo 'Time Machine' can jump forward days without touching real time.
Times are Pakistan local time (UTC+5, no daylight saving), stored without tzinfo."""
from datetime import datetime, timedelta, timezone

PKT = timezone(timedelta(hours=5))
_offset = timedelta(0)


def now() -> datetime:
    return (datetime.now(PKT) + _offset).replace(tzinfo=None, microsecond=0)


def advance(hours: float = 0, minutes: float = 0) -> datetime:
    global _offset
    _offset += timedelta(hours=hours, minutes=minutes)
    return now()


def jump_to(target: datetime) -> datetime:
    global _offset
    real = datetime.now(PKT).replace(tzinfo=None)
    if target > real + _offset:
        _offset = target - real
    return now()


def reset() -> datetime:
    global _offset
    _offset = timedelta(0)
    return now()


def offset_hours() -> float:
    return round(_offset.total_seconds() / 3600, 2)


def set_time(target: datetime) -> datetime:
    """Set the simulated clock to any moment (tests and demo setup)."""
    global _offset
    _offset = target - datetime.now(PKT).replace(tzinfo=None)
    return now()
