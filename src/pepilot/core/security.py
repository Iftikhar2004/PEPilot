"""Signed, case-specific links so a clinician can approve from their phone without logging in."""
import hashlib
import hmac
from typing import Optional

from .config import settings


def approval_token(case_id: int) -> str:
    return hmac.new(settings.SECRET_KEY.encode(), f"approve:{case_id}".encode(), hashlib.sha256).hexdigest()[:32]


def valid_approval(case_id: int, token: str) -> bool:
    return hmac.compare_digest(approval_token(case_id), token or "")


def approval_path(case_id: int) -> str:
    return f"/approve/{case_id}/{approval_token(case_id)}"


def approval_url(case_id: int, base: Optional[str] = None) -> Optional[str]:
    base = (base or settings.PUBLIC_BASE_URL or "").rstrip("/")
    return f"{base}{approval_path(case_id)}" if base else None
