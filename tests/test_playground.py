from fastapi.testclient import TestClient
from backend.main import create_app
from backend.attacks.scenarios import run, LabOptions
from backend.core.audit import events
from backend.core.trust import eigen
import pytest


@pytest.mark.parametrize(
    "name,count",
    [
        ("impersonation", 9),
        ("fake_reviews", 17),
        ("bad_work", 1),
        ("scope", 1),
        ("tamper", 1),
    ],
)
def test_comparison(name, count):
    result = run(name, LabOptions(puppets=8, spam=17, replays=7, citations=3))
    assert result["comparison"]["baseline"] == count
    assert result["comparison"]["defended"] == 0
    assert result["integrity"]["valid"]
    if name == "fake_reviews":
        assert result["unseeded_trust"] > result["after"]["trust"] == 0
    if name == "bad_work":
        invalid = next(
            e
            for e in result["trace"]
            if e["kind"] == "Artifact" and e["data"]["worker"] == "LazySaboteur"
        )
        assert (
            len(invalid["data"]["submission"]["payload"]["artifact"]["questions"]) == 3
        )


def test_bounded_settings():
    with TestClient(create_app(":memory:", 0)) as c:
        for invalid in [
            {"spam": 31},
            {"puppets": 0},
            {"fault": "unknown"},
            {"extra": 1},
        ]:
            assert c.post("/api/attacks/fake_reviews", json=invalid).status_code == 422
        result = c.post("/api/attacks/fake_reviews", json={"spam": 3}).json()
        assert len(result["codes"]) == 3


def test_recovery_interval():
    result = run("worker_failure", LabOptions(every=2))
    assert [x["recovered"] for x in result["runs"]] == [False, True, False]
    assert len(result["recovery_ms"]) == 1
    assert result["runs"][1]["builder"] == "ReviewDeckAgent"


def test_math_reconciles():
    explanation = {}
    scores = eigen(
        ["a", "b", "c"], {"a"}, {("a", "b"): 2, ("a", "c"): -2}, explain=explanation
    )
    for key, data in explanation["agents"].items():
        assert scores[key] == pytest.approx(
            data["seed"] + sum(x["contribution"] for x in data["incoming"])
        )
    assert scores["c"] == 0 and explanation["residual"] < 1e-6
