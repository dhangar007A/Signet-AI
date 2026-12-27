from concurrent.futures import ThreadPoolExecutor
from threading import Event
import pytest
from fastapi.testclient import TestClient
from backend.main import create_app
from backend.core.orchestrator import pipeline
from backend.agents.verifier import AuditVerifierAgent


def test_discovery_failure_is_auditable():
    with TestClient(create_app(":memory:", 0)) as client:
        did = client.get("/api/state").json()["agents"][1]["agent_id"]
        client.post(f"/api/agents/{did}/pause")
        assert client.post("/api/tasks").status_code == 409
        entries = client.get("/api/state").json()["events"]
        decision = next(e["data"] for e in entries if e["kind"] == "Discovery")
        assert decision["chosen"] is None
        assert "paused" in decision["candidates"][1]["rejected"]


def test_custom_brief():
    brief = {
        "topic": "Shapes",
        "passages": {
            str(i): f"Shape {i} | A shape with {i} sides" for i in range(3, 8)
        },
    }
    with TestClient(create_app(":memory:", 0)) as client:
        result = client.post("/api/tasks", json=brief).json()
        assert result["packet"]["topic"] == "Shapes"
        assert result["audit"]["passed"]
        assert {q["source_quote_id"] for q in result["quiz"]["questions"]} == set(
            brief["passages"]
        )


def test_repeat(s):
    for _ in range(3):
        result = pipeline(s)
        assert result["audit"]["passed"]
        assert len(result["quiz"]["questions"]) == 5
    assert (
        s.sql("SELECT count(*) FROM receipts WHERE envelope IS NOT NULL").fetchone()[0]
        == 9
    )


@pytest.mark.parametrize(
    "field,value",
    [("answer", 2), ("answer", 9), ("source_quote_id", "none"), ("explanation", "x")],
)
def test_contract(s, field, value):
    result = pipeline(s)
    result["quiz"]["questions"][0][field] = value
    assert not AuditVerifierAgent.run(result["packet"], result["quiz"])["passed"]


def test_duplicate(s):
    result = pipeline(s)
    questions = result["quiz"]["questions"]
    questions[1] = questions[0]
    assert (
        "DUPLICATE_QUESTION"
        in AuditVerifierAgent.run(result["packet"], result["quiz"])["errors"]
    )


def test_rest(tmp_path):
    path = tmp_path / "mesh.db"
    with TestClient(create_app(path, 0)) as client:
        assert client.post("/api/tasks").json()["audit"]["passed"]
        assert (
            client.post(
                "/api/tasks", headers={"Origin": "https://example.org"}
            ).status_code
            == 403
        )
        agents = client.get("/api/state").json()["agents"]
        assert "secret" not in agents[0]
    with TestClient(create_app(path, 0)) as client:
        assert agents == client.get("/api/state").json()["agents"]
        assert client.get("/api/audit/verify").json()["valid"]


@pytest.mark.parametrize("action", ["pause", "kill"])
def test_interrupt(monkeypatch, action):
    import backend.core.orchestrator as runner

    entered, release = Event(), Event()
    original = runner.execute

    def hold(*args):
        entered.set()
        assert release.wait(8)
        return original(*args)

    monkeypatch.setattr(runner, "execute", hold)
    with TestClient(create_app(":memory:", 0)) as client, ThreadPoolExecutor() as pool:
        future = pool.submit(client.post, "/api/tasks")
        assert entered.wait(8)
        did = client.get("/api/state").json()["agents"][1]["agent_id"]
        assert client.post(f"/api/agents/{did}/{action}").is_success
        release.set()
        assert future.result().status_code == 409
        assert not any(
            e["kind"] == "Artifact" for e in client.get("/api/state").json()["events"]
        )
