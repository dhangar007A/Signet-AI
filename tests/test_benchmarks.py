from backend.attacks.benchmarks import benchmark


def test_measured_populations():
    data = benchmark()
    assert [(m["count"], m["total"]) for m in data["metrics"]] == [
        (2, 2),
        (5, 5),
        (0, 25),
        (0, 20),
        (0, 78),
    ]
    assert [r["puppets"] for r in data["rings"]] == [3, 5, 8, 10]
    for row in data["rings"]:
        assert row["ring_mass"] == 0 and row["target_uniform"] > 0
        assert row["residual"] < 1e-6 and row["audit"]["valid"]
    assert data["elapsed_ms"] >= data["failover_ms"] >= 0
