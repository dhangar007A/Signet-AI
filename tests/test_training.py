from backend.core.training import train
from backend.core.trust import trust_floor
from backend.main import create_app
from fastapi.testclient import TestClient


def test_progression():
    trial = train("trial")
    assert trial["selected"] != "Apprentice"
    assert train("promote")["selected"] == "Apprentice"
    assert train("quarantine")["steps"][-1]["status"] == "quarantined"
    run = train("rehabilitate")
    assert run["integrity"]["valid"]
    assert run["steps"][-1]["sponsors"] == 2 and run["steps"][-1]["strikes"] == 1
    assert run["steps"][-1]["permissions"] == ["practice:quiz", "write:draft_quiz"]
    assert run["selected"] == "Apprentice"
    assert run["steps"][4]["permissions"] == ["practice:quiz"]


def test_isolation_and_floor():
    assert trust_floor(5) == 0.15 and trust_floor(10) == 0.075
    with TestClient(create_app(":memory:", 0)) as c:
        before = c.get("/api/state").json()["agents"]
        assert c.post("/api/training/rehabilitate").is_success
        assert c.get("/api/state").json()["agents"] == before


def test_named_trainee_and_sponsor_independence():
    with TestClient(create_app(":memory:", 0)) as c:
        newcomer = {"name": "Nova", "owner": "orbit"}
        result = c.post("/api/training/promote", json=newcomer).json()
        assert result["selected"] == "Nova"
        assert result["profile"]["signature"]
        newcomer["owner"] = "atlas"
        blocked = c.post("/api/training/quarantine", json=newcomer).json()
        assert blocked["steps"][-1]["permissions"] == ["practice:quiz"]
        assert blocked["selected"] != "Nova"
        assert c.post("/api/training/trial", json={"name": "scoutagent"}).status_code == 422
