import pytest
from fastapi.testclient import TestClient
from backend.main import create_app
from backend.core.proof import inspect_proof


@pytest.mark.parametrize("inject", [False, True])
def test_assessment(inject):
    with TestClient(create_app(":memory:", 0)) as client:
        r = client.post(
            "/api/assessment",
            params={"simulate_error": inject},
            json={"answers": [42, 16, None, 64], "weights": [2, 3, 1, 4]},
        ).json()
        packet = r["packet"]
        assert packet["grade"] == dict(marks=[2, 0, 0, 4], earned=6, possible=10)
        assert packet["analysis"]["missing"] == [3]
        assert r["proof"]["valid"] and r["integrity"]["valid"]
        failures = [e["data"]["reason"] for e in r["trace"] if e["kind"] == "Failover"]
        assert failures == ([["UNSUPPORTED_MARK_1"]] if inject else [])
        assert not inspect_proof(packet, "untrusted")["valid"]
        packet["grade"]["earned"] = 10
        assert inspect_proof(packet, r["issuer"])["reason"] == "ARTIFACT_CHANGED"


def test_no_student_info():
    with TestClient(create_app(":memory:", 0)) as c:
        assert (
            c.post(
                "/api/assessment",
                json={"answers": [1, 2, 3, 4], "weights": [1] * 4, "student": "test"},
            ).status_code
            == 422
        )
