"""Optional HTTP Basic auth for the dashboard and API (set DASHBOARD_PASSWORD; any username)."""
import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from ..core.config import settings

_basic = HTTPBasic(auto_error=False)


def require_staff(creds: HTTPBasicCredentials | None = Depends(_basic)) -> None:
    if not settings.DASHBOARD_PASSWORD:
        return
    if creds is None or not secrets.compare_digest(creds.password.encode(), settings.DASHBOARD_PASSWORD.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Staff login required",
                            headers={"WWW-Authenticate": "Basic"})
