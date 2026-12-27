import pytest
from fastapi.testclient import TestClient
from backend.main import create_app
from backend.attacks.scenarios import run


def test_spoof():
    r = run("impersonation")
    assert r["codes"] == ["INVALID_SIGNATURE", "INVALID_SIGNATURE", "REPLAY_DETECTED"]
    assert r["victim_before"] == r["victim_after"]


def test_ring():
    r = run("fake_reviews")
    assert r["codes"] == ["MISSING_VALID_RECEIPT"] * 5
    assert r["after"]["trust"] == 0
    alerts = [e["data"]["reason"] for e in r["trace"] if e["kind"] == "Alert"]
    assert (
        alerts.count("Same owner") == 4
        and "No anchor path" in alerts
        and "Registration burst" in alerts
    )


def test_failover():
    r = run("bad_work")
    assert r["choices"] == [
        "ScoutAgent",
        "LazySaboteur",
        "QuizBuilderAgent",
        "AuditVerifierAgent",
    ]
    assert r["slash"]["before"] > 0.15 > r["slash"]["after"]
    assert r["result"]["audit"]["passed"]
    assert {"FABRICATED_CITATION", "INVALID_SCHEMA"} <= set(r["codes"])


@pytest.mark.parametrize("name", ["impersonation", "fake_reviews", "bad_work"])
def test_isolation(name):
    with TestClient(create_app(":memory:")) as c:
        initial = c.get("/api/state").json()["agents"]
        r = c.post("/api/attacks/" + name).json()
        assert r["integrity"]["valid"] and r["after"]["status"] == "quarantined"
        assert initial == c.get("/api/state").json()["agents"]
        assert c.get("/api/audit/verify").json()["valid"]
