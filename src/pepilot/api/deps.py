"""Optional HTTP Basic auth for the dashboard and API (set DASHBOARD_PASSWORD; any username)."""
import secrets

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from ..core.config import settings

_basic = HTTPBasic(auto_error=False)


def require_staff(creds: HTTPBasicCredentials | None = Depends(_basic)) -> None:
    if not settings.DASHBOARD_PASSWORD:
        return
    if creds is None or not secrets.compare_digest(creds.password.encode(), settings.DASHBOARD_PASSWORD.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Staff login required",
                            headers={"WWW-Authenticate": "Basic"})


def require_admin(x_admin_password: str | None = Header(default=None)) -> None:
    """Reset, demo clock and evaluation runs change the shared demo or spend the AI quota: on a public deployment
    only the presenter may use them. Off when ADMIN_PASSWORD is empty (local development)."""
    if not settings.ADMIN_PASSWORD:
        return
    if not x_admin_password or not secrets.compare_digest(x_admin_password.encode(), settings.ADMIN_PASSWORD.encode()):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "admin password required")
