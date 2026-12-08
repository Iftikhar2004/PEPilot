"""On a public deployment, only the presenter may reset the demo, move the demo clock or spend AI quota on evaluation."""
from fastapi.testclient import TestClient

from pepilot.core.config import settings
from pepilot.main import app


def test_demo_controls_locked_with_admin_password(monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_PASSWORD", "presenter-secret")
    with TestClient(app) as client:
        for path, body in [("/api/demo/reset", None), ("/api/demo/time", {"hours": 1}), ("/api/eval/run", None)]:
            assert client.post(path, json=body).status_code == 403, path
            assert client.post(path, json=body, headers={"X-Admin-Password": "wrong"}).status_code == 403, path
        ok = client.post("/api/demo/time", json={"preset": "reset"}, headers={"X-Admin-Password": "presenter-secret"})
        assert ok.status_code == 200
        # everything a visitor needs stays open
        assert client.get("/api/cases").status_code == 200
        assert client.get("/api/status").status_code == 200


def test_demo_controls_open_without_admin_password(monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_PASSWORD", "")
    with TestClient(app) as client:
        assert client.post("/api/demo/time", json={"preset": "reset"}).status_code == 200
