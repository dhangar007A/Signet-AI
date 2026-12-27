import os
import pytest
from fastapi.testclient import TestClient
from backend.main import create_app
from backend.core.orchestrator import pipeline
from backend.core.audit import events
from backend.core.crypto import verify, unsigned
from backend.models import SignedEnvelope
from backend.agents.worker import validate_grant
from backend.core.registry import card
from backend.core.leases import issue


def test_worker_checks_lease_even_if_coordinator_does_not(s):
    scout, issuer = s.named("ScoutAgent"), s.named("Orchestrator")
    scope = "read:curriculum_docs"
    lease = issue(s, "t", "a", issuer, scout, [scope])
    job = dict(
        task_id="t",
        subtask_id="a",
        requester=issuer,
        scope=scope,
        lease_id=lease.lease_id,
    )
    public = card(s, issuer).public_key_b64
    validate_grant(job, scout, public, lease.model_dump())
    with pytest.raises(ValueError, match="WORKER_GRANT_MISMATCH"):
        validate_grant(
            dict(job, scope="write:draft_quiz"), scout, public, lease.model_dump()
        )
    with pytest.raises(ValueError, match="INVALID_SIGNATURE"):
        validate_grant(job, scout, public, dict(lease.model_dump(), expires_at=0))


def test_invalid_brief_never_starts_worker():
    with TestClient(create_app(":memory:", 0)) as client:
        brief = client.get("/api/brief").json()
        brief["passages"]["DS-01"] = "No separator here"
        assert client.post("/api/tasks", json=brief).status_code == 422
        assert not any(
            e["kind"] == "Task started"
            for e in client.get("/api/state").json()["events"]
        )


@pytest.mark.parametrize(
    "fault,code", [("crash", "WORKER_EXITED"), ("timeout", "WORKER_TIMEOUT")]
)
def test_failed_process_excluded(s, fault, code):
    primary = s.named("QuizBuilderAgent")
    result = pipeline(s, faults={primary: fault})
    assert result["receipts"][1]["worker"] == s.named("ReviewDeckAgent")
    assert s.get(primary)["strikes"] == 0
    assert s.sql("SELECT count(*) FROM leases WHERE revoked=0").fetchone()[0] == 0
    assert [e["data"]["reason"] for e in events(s) if e["kind"] == "Failover"] == [
        [code]
    ]


def test_signed_process_bids_and_retry():
    with TestClient(create_app(":memory:", 0)) as client:
        headers = {"Idempotency-Key": "demo-retry"}
        result = client.post("/api/tasks", headers=headers).json()
        assert client.post("/api/tasks", headers=headers).json() == result
        brief = client.get("/api/brief").json()
        brief["topic"] = "different"
        assert client.post("/api/tasks", headers=headers, json=brief).status_code == 409
        state = client.get("/api/state").json()
        events = state["events"]
        assert sum(e["kind"] == "Task started" for e in events) == 1
        proposals = [e for e in events if e["kind"] == "Signed proposal"]
        assert len(proposals) == 4
        pids = set()
        for e in proposals:
            bid = SignedEnvelope.model_validate(e["data"]["envelope"])
            public = next(
                a["public_key_b64"]
                for a in state["agents"]
                if a["agent_id"] == bid.agent_id
            )
            verify(public, unsigned(bid), bid.signature)
            assert bid.payload["task_id"] == result["task_id"]
            pids.add(bid.payload["pid"])
            assert e["id"] < next(
                x["id"]
                for x in events
                if x["kind"] == "Discovery"
                and x["data"]["skill"] == bid.payload["subtask_id"]
            )
        assert len(pids) == 4 and os.getpid() not in pids
