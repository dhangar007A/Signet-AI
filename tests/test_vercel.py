from fastapi.testclient import TestClient

from backend import main


def test_custom_local_dashboard_port():
    origin = "http://127.0.0.1:8034"
    with TestClient(main.create_app(":memory:", 0), base_url=origin) as client:
        assert client.post("/api/attacks/impersonation", headers={"Origin": origin}).is_success
        assert client.post("/api/attacks/impersonation", headers={"Origin": "http://other.invalid"}).status_code == 403


def test_vercel_dashboard_origin(monkeypatch):
    monkeypatch.setattr(main, "ON_VERCEL", True)
    monkeypatch.delenv("SIGNET_OPERATOR_TOKEN", raising=False)
    origin = "https://signet-ai-preview.vercel.app"
    with TestClient(main.create_app(":memory:", 0), base_url=origin) as client:
        assert client.get("/api/state").json()["agents"]
        assert client.post("/api/tasks", headers={"Origin": origin}).is_success
        assert client.post("/api/tasks", headers={"Origin": origin + ".example.org"}).status_code == 403
        assert client.get("/").status_code == 404
        state = client.get("/api/state?after=9999&registry=previous").json()
        assert state["events"][0]["id"] == 1
        assert state["temporary"]
        assert not client.get("/api/state", params={"after": 9999, "registry": state["registry"]}).json()["events"]
