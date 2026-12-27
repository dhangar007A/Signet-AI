from copy import deepcopy
import json
import sqlite3
import pytest
from fastapi.testclient import TestClient
from backend.main import create_app
from backend.core.proof import inspect_proof
from backend.core.orchestrator import pipeline
from backend.core.audit import events
from backend.core.registry import card, control
from backend.core.trust import settle
from backend.attacks.scenarios import run


def test_verified_without_db(s):
    proof = pipeline(s)
    data = json.loads(json.dumps(proof, sort_keys=True))
    result = inspect_proof(data, s.named("Orchestrator"))
    assert result["valid"] and result["signatures"] == 7
    assert not inspect_proof(data, s.named("ScoutAgent"))["valid"]


@pytest.mark.parametrize(
    "field", ["packet", "quiz", "audit", "brief", "receipts", "signature", "keys"]
)
def test_tamper(s, field):
    data = pipeline(s)
    if field == "receipts":
        data[field][1]["worker_signature"] = data[field][0]["worker_signature"]
    elif field == "signature":
        data[field] = ""
    elif field == "keys":
        data[field][data["coordinator"]] = data[field][s.named("ScoutAgent")]
    else:
        data[field]["topic"] = "Edited"
    assert not inspect_proof(data, s.named("Orchestrator"))["valid"]


def test_live_backup(s):
    first = pipeline(s)
    assert first["receipts"][1]["worker"] == s.named("QuizBuilderAgent")
    control(s, s.named("QuizBuilderAgent"), "pause")
    second = pipeline(s)
    assert second["receipts"][1]["worker"] == s.named("ReviewDeckAgent")
    assert second["quiz"] != first["quiz"]
    assert inspect_proof(second, s.named("Orchestrator"))["valid"]
    choices = [
        e["data"]
        for e in events(s)
        if e["kind"] == "Discovery" and e["data"]["skill"] == "rubric_synthesis"
    ]
    assert len([c for c in choices[0]["candidates"] if not c["rejected"]]) == 2


def test_bad_work_proof_excludes_failed_delivery():
    report = run("bad_work")
    data = report["result"]
    assert inspect_proof(data, data["coordinator"])["valid"]
    assert len([e for e in report["trace"] if e["kind"] == "Failover"]) == 1


def test_duplicate_settlement(s):
    args = ("T", "subtask", s.named("Orchestrator"), s.named("ScoutAgent"), {}, True)
    settle(s, *args)
    with pytest.raises(sqlite3.IntegrityError):
        settle(s, *args)


def test_reject_edited_card(s):
    scout = s.named("ScoutAgent")
    s.sql(
        "UPDATE agents SET card=json_set(card,'$.owner_id','changed') WHERE id=?",
        (scout,),
    )
    with pytest.raises(ValueError, match="INVALID_SIGNATURE"):
        card(s, scout)


def test_proof_endpoint():
    with TestClient(create_app(":memory:", 0)) as client:
        original = client.post("/api/tasks").json()
        assert client.post("/api/proofs/verify", json=original).json()["valid"]
        edited = deepcopy(original)
        edited["quiz"]["questions"][0]["answer"] = 3
        result = client.post("/api/proofs/verify", json=edited).json()
        assert result == dict(
            valid=False, reason="ARTIFACT_CHANGED", stage="rubric_synthesis"
        )
        assert client.get("/api/tasks/latest").json() == original
