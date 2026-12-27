import pytest
from backend.core.trust import eigen, settle, review, recalc
from backend.core.registry import actor, card


def test_mass():
    t = eigen("abcd", {"a"}, {("a", "b"): 1, ("c", "d"): 100, ("d", "c"): 100})
    assert sum(t.values()) == pytest.approx(1)
    assert t["c"] == t["d"] == 0
    assert t["b"] == pytest.approx(4 / 9, abs=1e-6)


def test_consumed_and_corrupt(s):
    a, b = s.named("ScoutAgent"), s.named("QuizBuilderAgent")
    r = settle(s, "t", "x", a, b, {}, True)

    def submit():
        review(
            s,
            actor(s, a).envelope(
                "review", target=b, rating=5, task_receipt_id=r.task_receipt_id
            ),
        )

    with pytest.raises(ValueError, match="MISSING_VALID_RECEIPT"):
        submit()
    r.artifact_hash = "changed"
    s.sql("UPDATE receipts SET envelope=NULL,body=?", (r.model_dump_json(),))
    with pytest.raises(ValueError, match="INVALID_SIGNATURE"):
        submit()


def test_two_strikes(s):
    a, b = s.named("ScoutAgent"), s.named("QuizBuilderAgent")
    for i in range(2):
        settle(s, str(i), "x", a, b, {}, False)
        recalc(s)
    assert card(s, b).status == "quarantined" and s.get(b)["score"] > 0.15
