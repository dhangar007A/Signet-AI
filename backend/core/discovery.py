from .registry import card
from .trust import records, trust_floor
from .audit import log

SYNONYMS = {
    "source_extraction": {"research", "fact_extraction"},
    "rubric_synthesis": {"quiz_design", "assessment"},
    "fact_verification": {"audit", "citation_check"},
}


def discover(s, skill, scope, excluded=(), min_trust_threshold=None, *, solicit=None):
    trace = []
    with s.lock:
        history = [(r.worker, r.verified) for r, w in records(s) if w]
        candidates = [(row, card(s, row["id"])) for row in s.rows()]
    if min_trust_threshold is None:
        min_trust_threshold = trust_floor(
            sum(profile.is_seed_anchor for _, profile in candidates)
        )
    for row, a in candidates:
        tags = {c.tag for c in a.capabilities}
        match = 1 if skill in tags else 0.8 if tags & SYNONYMS.get(skill, set()) else 0
        allowed = scope in a.allowed_permissions
        capability = 0.8 * match + 0.2 * allowed
        outcomes = [ok for worker, ok in history if worker == a.agent_id]
        reliability = (1 + sum(outcomes)) / (2 + len(outcomes))
        score = 0.45 * capability + 0.40 * row["score"] + 0.15 * reliability
        reasons = [
            reason
            for test, reason in [
                (a.status != "active", a.status),
                (a.agent_id in excluded, "failed earlier"),
                (row["score"] < min_trust_threshold, "below threshold"),
                (not match, "skill missing"),
                (not allowed, "permission missing"),
            ]
            if test
        ]
        proposal = None
        if solicit and not reasons:
            proposal = solicit(a, sum(outcomes), len(outcomes))
            if not proposal:
                reasons.append("no valid signed bid")
        trace.append(
            dict(
                proposal=proposal,
                name=a.name,
                id=a.agent_id,
                capability=capability,
                trust=row["score"],
                reliability=reliability,
                score=score,
                rejected=reasons,
            )
        )
    winner = max(
        (x for x in trace if not x["rejected"]), key=lambda x: x["score"], default=None
    )
    log(
        s,
        "Discovery",
        floor=min_trust_threshold,
        skill=skill,
        scope=scope,
        chosen=winner and winner["name"],
        candidates=trace,
    )
    if not winner:
        raise ValueError("NO_ELIGIBLE_WORKER")
    return winner["id"]
