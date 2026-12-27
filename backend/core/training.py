"""Run a fresh supervised onboarding exercise up to an operator-selected milestone."""

from backend.db import Store
from backend.agents.quiz_builder import ReviewDeckAgent
from backend.agents.scout import ScoutAgent, DEFAULT
from backend.agents.verifier import AuditVerifierAgent
from .orchestrator import seed, skill, STEPS
from .registry import actor, card, check, control, enroll
from .crypto import sign, unsigned
from .leases import gate, issue
from .trust import settle, recalc, trust_floor
from .discovery import discover
from .audit import log, events, verify_chain

PRACTICE = "practice:quiz"
WRITE = STEPS[1][2]


def permissions(s, worker, scopes):
    profile = card(s, worker)
    profile.allowed_permissions = scopes
    profile.signature = sign(actor(s, worker).key, unsigned(profile))
    s.sql("UPDATE agents SET card=? WHERE id=?", (profile.model_dump_json(), worker))
    log(s, "Permission change", worker=profile.name, scopes=scopes)


def exercise(s, worker, mentor, number, corrupt):
    signer = actor(s, worker)
    task = f"practice-{number}"
    scope = WRITE if corrupt else PRACTICE
    context = dict(task_id=task, subtask_id="practice", scope=scope)
    check(s, signer.envelope("bid", **context), "bid")
    token = issue(s, task, "practice", mentor, worker, [scope])
    context["lease_id"] = token.lease_id
    gate(s, token, signer.envelope("execute", **context), "execute", scope)
    packet = ScoutAgent.run(DEFAULT)
    packet["facts"] = packet["facts"][number:] + packet["facts"][:number]
    quiz = ReviewDeckAgent.run(packet)
    if corrupt:
        quiz["questions"][0]["answer"] = 0
    submitted = signer.envelope("submit", artifact=quiz, **context)
    gate(s, token, submitted, "submit", scope)
    s.sql("UPDATE leases SET revoked=1 WHERE id=?", (token.lease_id,))
    verdict = AuditVerifierAgent.run(packet, quiz)
    log(s, "Verification", worker="Apprentice", **verdict)
    receipt = settle(s, task, "practice", mentor, worker, quiz, verdict["passed"])
    recalc(s)
    return receipt


def train(stage):
    s = Store(":memory:")
    try:
        seed(s)
        worker = enroll(s, "Apprentice", "training", [skill(STEPS[1])], [PRACTICE])
        steps = []
        sponsors = set()
        floor = trust_floor(sum(card(s, row["id"]).is_seed_anchor for row in s.rows()))

        def record(label):
            profile = card(s, worker)
            steps.append(
                dict(
                    label=label,
                    status=profile.status,
                    permissions=profile.allowed_permissions,
                    trust=s.get(worker)["score"],
                    strikes=s.get(worker)["strikes"],
                    sponsors=len(sponsors),
                )
            )

        record("Enrolled")
        plan = [
            "ScoutAgent",
            "AuditVerifierAgent",
            "ScoutAgent",
            "AuditVerifierAgent",
            "ReviewDeckAgent",
        ]
        limit = {"trial": 1, "promote": 2, "quarantine": 3, "rehabilitate": 5}[stage]
        for n, name in enumerate(plan[:limit], 1):
            if n == 4:
                control(s, worker, "release", "Operator approved supervised retraining")
                record("Supervised return")
            mentor = s.named(name)
            receipt = exercise(s, worker, mentor, n, n == 3)
            profile = card(s, worker)
            if not receipt.verified:
                sponsors.clear()
                permissions(s, worker, [PRACTICE])
                record("Wrong answer rejected")
                continue
            sponsor = card(s, mentor)
            if sponsor.is_seed_anchor and sponsor.owner_id != profile.owner_id:
                sponsors.add(sponsor.owner_id)
            if (
                len(sponsors) >= 2
                and s.get(worker)["score"] >= floor
                and profile.status == "active"
            ):
                permissions(s, worker, [PRACTICE, WRITE])
                record("Draft access earned")
            else:
                record("Trial passed")
        winner = discover(s, STEPS[1][1], WRITE)
        return dict(
            steps=steps,
            selected=card(s, winner).name,
            floor=floor,
            trace=events(s),
            integrity=verify_chain(s),
        )
    finally:
        s.db.close()
