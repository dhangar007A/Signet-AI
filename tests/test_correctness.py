import pytest
from backend.attacks.correctness import challenge, Challenge
from backend.agents import quiz_builder


@pytest.mark.parametrize(
    "case,authentic,error",
    [
        ("valid", True, None),
        ("wrong_answer", False, "WRONG_ANSWER"),
        ("wrong_source", True, "CITATION_MISMATCH"),
        ("misleading", True, "UNSUPPORTED_EXPLANATION"),
        ("edited", False, "WRONG_ANSWER"),
        ("signed_wrong", True, "WRONG_ANSWER"),
    ],
)
def test_challenge(case, authentic, error):
    for question in range(1, 6):
        r = challenge(Challenge(case=case, question=question))
        assert r["authentic"] is authentic and r["accepted"] == (case == "valid")
        if error:
            assert error in r["errors"]


def test_generator_bug_is_independently_detected(monkeypatch):
    monkeypatch.setattr(
        quiz_builder, "prompt", lambda f, b: "Incorrect " + f["concept"]
    )
    assert "UNKNOWN_PROMPT" in challenge(Challenge(case="valid"))["errors"]
