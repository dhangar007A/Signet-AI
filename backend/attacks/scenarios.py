from backend.db import Store
from time import perf_counter
from .comparison import LabOptions, compare
from .resilience import EXTRAS
from backend.agents.bad_agents import ShadowSpoofer
from backend.core.registry import enroll, actor, card, control
from backend.core.orchestrator import seed, pipeline, skill, STEPS
from backend.core.trust import review, settle, recalc, eigen, records
from collections import Counter
from backend.core.leases import issue, gate
from backend.core.audit import log, events, verify_chain


def snapshot(s, agent):
    a = card(s, agent)
    return dict(
        name=a.name,
        trust=s.get(agent)["score"],
        status=a.status,
        strikes=s.get(agent)["strikes"],
    )


def blocked(s, fn):
    try:
        fn()
    except ValueError as exc:
        log(s, "Attack blocked", reason=str(exc))
        return str(exc)
    raise RuntimeError("Unexpected acceptance")


def impersonation(s, options):
    victim = s.named("ScoutAgent")
    rogue = enroll(s, "ShadowSpoofer", "shadow")
    attacker = ShadowSpoofer(s.get(rogue)["secret"])
    before, original = snapshot(s, rogue), snapshot(s, victim)
    scope = STEPS[0][2]
    lease = issue(s, "capture", STEPS[0][1], s.named("Orchestrator"), victim, [scope])
    captured = actor(s, victim).envelope(
        "bid",
        lease_id=lease.lease_id,
        task_id="capture",
        subtask_id=STEPS[0][1],
        scope=scope,
    )
    gate(s, lease, captured, "bid", scope)
    samples = [attacker.forge(victim, action) for action in ("bid", "submit")]
    samples += [captured] * options.replays
    codes = [
        blocked(s, lambda: gate(s, lease, env, env.payload["action"], scope))
        for env in samples
    ]
    # Identity attribution comes from the harness, never the forged DID.
    log(s, "Alert", reason="Harness-linked spoofer", agent=rogue)
    control(s, rogue, "quarantine", "linked spoofing attempt")
    return dict(
        attempt="Forge Scout’s bid and artifact, then replay its signed bid.",
        response="Rejected both forgeries and the reused nonce. Quarantined the known test signer.",
        codes=codes,
        before=before,
        after=snapshot(s, rogue),
        victim_before=original,
        victim_after=snapshot(s, victim),
        comparison=compare(
            samples,
            lambda env: env.agent_id == victim,
            len(codes),
            "Unauthorized messages accepted",
            "Trust the claimed DID alone.",
        ),
    )


def fake_reviews(s, options):
    ring = [
        enroll(s, name, "shady" if i < 3 else f"alias-{i}")
        for i, name in enumerate(
            ["ShadyAgent"] + [f"Sybil_{i}" for i in range(1, options.puppets + 1)]
        )
    ]
    target = ring[0]
    before = snapshot(s, target)
    codes = []
    samples = []
    for i in range(options.spam):
        env = actor(s, ring[1 + i % options.puppets]).envelope(
            "review", target=target, rating=5
        )
        samples.append(env)
        codes.append(blocked(s, lambda: review(s, env)))
    for i, agent in enumerate(ring[1:]):
        for a, b in [(agent, target), (target, agent)]:
            settle(s, f"dummy-{i}-{a}", "echo", a, b, {"echo": "ok"}, True)
    recalc(s)
    discounted = s.sql("SELECT count(*) FROM receipts WHERE weight=0").fetchone()[0]
    ids = [r["id"] for r in s.rows()]
    # Same receipt graph with every identity pre-trusted, including the fake ones.
    edges = Counter(
        (r.requester, r.worker) for r, weight in records(s) if weight and r.verified
    )
    uniform = eigen(ids, set(ids), edges)
    return dict(
        attempt=f"{len(samples)} fake endorsements and {2*options.puppets} reciprocal jobs across {options.puppets-1} owners.",
        comparison=compare(
            samples,
            lambda e: e.payload["rating"] == 5,
            len(codes),
            "Unearned endorsements accepted",
            "Count every five-star rating.",
        ),
        response=f"{discounted} same-owner reviews carry zero weight. The remaining ring has no incoming anchor path.",
        proof="Ring mass starts at 0. Each iteration adds 0.8 × 0 + 0.2 × 0 = 0.",
        legitimate=snapshot(s, s.named("ScoutAgent")),
        unseeded_trust=uniform[target],
        codes=codes,
        before=before,
        after=snapshot(s, target),
    )


def bad_work(s, options):
    lazy = enroll(s, "LazySaboteur", "rogue", [skill(STEPS[1])], [STEPS[1][2]])
    for i, name in enumerate(
        ["Orchestrator", "Orchestrator", "ReviewDeckAgent", "ReviewDeckAgent"]
    ):
        settle(s, f"history-{i}", "fixture", s.named(name), lazy, {"previous": i}, True)
    settle(
        s,
        "history-scout",
        "fixture",
        s.named("ReviewDeckAgent"),
        s.named("ScoutAgent"),
        {"previous": "source"},
        True,
    )
    recalc(s)
    before = snapshot(s, lazy)
    result = pipeline(s, faulty=lazy, citations=options.citations)
    trace = events(s)
    errors = [
        e["data"]["errors"]
        for e in trace
        if e["kind"] == "Verification" and not e["data"]["passed"]
    ]
    choices = [e["data"]["chosen"] for e in trace if e["kind"] == "Discovery"]
    if not errors or choices[1:3] != ["LazySaboteur", "QuizBuilderAgent"]:
        raise RuntimeError("Failover not exercised")
    failure = next(
        e["id"]
        for e in trace
        if e["kind"] == "Verification" and not e["data"]["passed"]
    )
    attempts = [
        e["data"]["submission"]["payload"]
        for e in trace
        if e["kind"] == "Artifact" and e["data"]["worker"] == "LazySaboteur"
    ]
    return dict(
        attempt=f"Claim completion with a malformed quiz and {options.citations} fabricated citation(s).",
        comparison=compare(
            attempts,
            lambda x: x["status"] == "completed",
            len(errors),
            "Bad deliveries accepted",
            "Trust the worker's completion flag.",
        ),
        recovery_ms=[
            trace[-1]["timestamp"]
            - next(e["timestamp"] for e in trace if e["kind"] == "Failover")
        ],
        response="Rejected the quiz. Two prior requester wins minus three fell to zero. Rediscovery selected QuizBuilderAgent.",
        slash=next(
            e["data"]["changes"]["LazySaboteur"]
            for e in trace
            if e["id"] > failure and e["kind"] == "Trust recalculated"
        ),
        codes=errors[0],
        choices=choices,
        before=before,
        after=snapshot(s, lazy),
        result=result,
    )


SCENARIOS = {f.__name__: f for f in (impersonation, fake_reviews, bad_work)}


def run(name, options=None):
    started = perf_counter()
    options = options or LabOptions()
    s = Store(":memory:")
    try:
        seed(s)
        report = (SCENARIOS | EXTRAS)[name](s, options)
        return dict(
            name=name,
            **report,
            trace=events(s),
            integrity=verify_chain(s),
            options=options.model_dump(),
            elapsed_ms=round((perf_counter() - started) * 1000),
        )
    finally:
        s.db.close()
