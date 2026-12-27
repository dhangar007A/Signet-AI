import secrets
from fastapi.testclient import TestClient
from backend.main import create_app
from backend.core.runtime import child_env
from backend.core.audit import log, verify_chain
from backend.core.checkpoint import create_checkpoint, compare_checkpoint


def test_private_worker_files(tmp_path):
    path = tmp_path / "registry.db"
    with TestClient(create_app(path, 0)) as c:
        s = c.app.state.store
        assert len(list((tmp_path / "registry.db.keys").glob("*.key"))) == 4
        assert all(r["secret"] is None for r in s.rows() if r["name"] != "Orchestrator")
        did = s.named("QuizBuilderAgent")
        assert c.post(f"/api/agents/{did}/pause").json()["status"] == "paused"
    with TestClient(create_app(path, 0)) as c:
        assert c.post(f"/api/agents/{did}/resume").json()["status"] == "active"
        assert c.post("/api/tasks").json()["receipts"][1]["worker"] == did


def test_operator_and_checkpoint(monkeypatch):
    token = secrets.token_urlsafe()
    monkeypatch.setenv("SIGNET_OPERATOR_TOKEN", token)
    assert "SIGNET_OPERATOR_TOKEN" not in child_env("QuizBuilderAgent")
    with TestClient(create_app(":memory:", 0)) as c:
        assert c.get("/api/state").status_code == 401
        assert c.post("/api/tasks").status_code == 401
        c.headers.update({"Authorization": "Bearer " + token})
        saved = c.get("/api/audit/checkpoint").json()
        assert c.post("/api/attacks/impersonation").is_success
        assert c.post("/api/audit/checkpoint", json=saved).json()["new_events"] == 1
        saved["count"] += 1
        assert not c.post("/api/audit/checkpoint", json=saved).json()["valid"]


def test_external_head_catches_removed_tail(s):
    log(s, "Final event")
    saved = create_checkpoint(s)
    s.sql("DROP TRIGGER immutable_delete")
    s.sql("DELETE FROM audit WHERE id=?", (saved.count,))
    assert verify_chain(s)["valid"]
    assert compare_checkpoint(s, saved)["reason"] == "PREFIX_CHANGED_OR_TRUNCATED"
