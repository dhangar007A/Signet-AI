from backend.db import Store
from backend.agents.bad_agents import ShadowSpoofer, LazySaboteur
from backend.core.registry import enroll, actor, card, control
from backend.core.orchestrator import seed, pipeline, skill, STEPS
from backend.core.trust import review, settle, recalc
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


def impersonation(s):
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
    codes = [
        blocked(
            s, lambda: gate(s, lease, attacker.forge(victim, action), action, scope)
        )
        for action in ("bid", "submit")
    ]
    codes.append(blocked(s, lambda: gate(s, lease, captured, "bid", scope)))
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
    )


def fake_reviews(s):
    ring = [
        enroll(s, name, "shady" if i < 3 else f"alias-{i}")
        for i, name in enumerate(["ShadyAgent"] + [f"Sybil_{i}" for i in range(1, 6)])
    ]
    target = ring[0]
    before = snapshot(s, target)
    codes = []
    for i, agent in enumerate(ring[1:]):
        env = actor(s, agent).envelope("review", target=target, rating=5)
        codes.append(blocked(s, lambda: review(s, env)))
    for i, agent in enumerate(ring[1:]):
        for a, b in [(agent, target), (target, agent)]:
            settle(s, f"dummy-{i}-{a}", "echo", a, b, {"echo": "ok"}, True)
    recalc(s)
    discounted = s.sql("SELECT count(*) FROM receipts WHERE weight=0").fetchone()[0]
    return dict(
        attempt="Five fake endorsements, followed by ten reciprocal dummy jobs across four owners.",
        response=f"{discounted} same-owner reviews carry zero weight. The remaining ring has no incoming anchor path.",
        proof="Ring mass starts at 0. Each iteration adds 0.8 × 0 + 0.2 × 0 = 0.",
        legitimate=snapshot(s, s.named("ScoutAgent")),
        codes=codes,
        before=before,
        after=snapshot(s, target),
    )


def bad_work(s):
    lazy = enroll(s, "LazySaboteur", "rogue", [skill(STEPS[1])], [STEPS[1][2]])
    for i, name in enumerate(["Orchestrator", "Orchestrator", "ReviewDeckAgent", "ReviewDeckAgent"]):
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
    result = pipeline(s, builders={lazy: LazySaboteur})
    trace = events(s)
    errors = [
        e["data"]["errors"]
        for e in trace
        if e["kind"] == "Verification" and not e["data"]["passed"]
    ]
    choices = [e["data"]["chosen"] for e in trace if e["kind"] == "Discovery"]
    if not errors or choices[1:3] != ["LazySaboteur", "QuizBuilderAgent"]:
        raise RuntimeError("Failover not exercised")
    failure = next(e["id"] for e in trace if e["kind"] == "Verification" and not e["data"]["passed"])
    return dict(
        attempt="Claim completion with a malformed quiz and a fabricated citation.",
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


def run(name):
    s = Store(":memory:")
    try:
        seed(s)
        report = SCENARIOS[name](s)
        return dict(name=name, **report, trace=events(s), integrity=verify_chain(s))
    finally:
        s.db.close()
