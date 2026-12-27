"""Bounded local experiments with explicit populations and denominators."""

from time import perf_counter
from backend.core.orchestrator import seed, pipeline
from backend.core.audit import verify_chain
from backend.core.training import train
from backend.db import Store
from .scenarios import LabOptions, run
from .correctness import Challenge, challenge


def ring_sweep():
    rows = []
    for size in (3, 5, 8, 10):
        r = run("fake_reviews", LabOptions(puppets=size, spam=3 * size))
        changes = [e["data"] for e in r["trace"] if e["kind"] == "Trust recalculated"][
            -1
        ]
        seeds = {
            e["data"]["name"]
            for e in r["trace"]
            if e["kind"] == "Registered" and e["data"]["anchor"]
        }
        quarantined = {
            e["data"]["agent"]
            for e in r["trace"]
            if e["kind"] == "Control" and e["data"]["status"] == "quarantined"
        }
        rows.append(
            dict(
                puppets=size,
                spam=r["comparison"]["total"],
                accepted=r["comparison"]["defended"],
                target_uniform=r["unseeded_trust"],
                target_approved=r["after"]["trust"],
                ring_mass=sum(
                    x["after"]
                    for key, x in changes["changes"].items()
                    if key not in seeds
                ),
                iterations=changes["calculation"]["iterations"],
                residual=changes["calculation"]["residual"],
                false_quarantines=len(seeds & quarantined),
                legitimate=len(seeds),
                elapsed_ms=r["elapsed_ms"],
                audit=r["integrity"],
            )
        )
    return rows


def benchmark():
    start = perf_counter()
    rings = ring_sweep()
    cases = []
    for kind in (
        "valid",
        "signed_wrong",
        "wrong_source",
        "misleading",
        "edited",
        "wrong_answer",
    ):
        outcomes = [challenge(Challenge(case=kind, question=i)) for i in range(1, 6)]
        cases.append(
            dict(
                case=kind,
                count=len(outcomes),
                accepted=sum(r["accepted"] for r in outcomes),
            )
        )
    normal = Store(":memory:")
    try:
        seed(normal)
        result = pipeline(normal)
        healthy = result["audit"]["passed"] and verify_chain(normal)["valid"]
    finally:
        normal.db.close()
    sabotage = run("bad_work")
    recovery_start = perf_counter()
    exercise = train("rehabilitate")
    recovery_ms = round((perf_counter() - recovery_start) * 1000)
    return dict(
        format="signet.benchmark.v1",
        rings=rings,
        challenges=cases,
        metrics=[
            dict(
                label="Verified workflows",
                count=int(healthy) + int(sabotage["result"]["audit"]["passed"]),
                total=2,
            ),
            dict(
                label="Valid quizzes accepted",
                count=cases[0]["accepted"],
                total=cases[0]["count"],
            ),
            dict(
                label="Corrupt quizzes accepted",
                count=sum(c["accepted"] for c in cases[1:]),
                total=sum(c["count"] for c in cases[1:]),
            ),
            dict(
                label="False quarantines",
                count=sum(r["false_quarantines"] for r in rings),
                total=sum(r["legitimate"] for r in rings),
            ),
            dict(
                label="Fake reviews accepted",
                count=sum(r["accepted"] for r in rings),
                total=sum(r["spam"] for r in rings),
            ),
        ],
        failover_ms=sabotage["recovery_ms"][0],
        training_ms=recovery_ms,
        rehabilitation=exercise["steps"],
        elapsed_ms=round((perf_counter() - start) * 1000),
    )
