from fastapi.testclient import TestClient

from backend import main


def test_vercel_dashboard_origin(monkeypatch):
    monkeypatch.setattr(main, "ON_VERCEL", True)
    monkeypatch.delenv("SIGNET_OPERATOR_TOKEN", raising=False)
    origin = "https://signet-ai-preview.vercel.app"
    with TestClient(main.create_app(":memory:", 0), base_url=origin) as client:
        assert client.get("/api/state").json()["agents"]
        assert client.post("/api/tasks", headers={"Origin": origin}).is_success
        assert client.post("/api/tasks", headers={"Origin": origin + ".example.org"}).status_code == 403
        assert client.get("/").status_code == 404
