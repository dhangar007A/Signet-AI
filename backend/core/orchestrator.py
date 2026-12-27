import time
import json
from uuid import uuid4
from backend.models import Skill, Brief, Facts, Quiz, Bundle, Verdict
from backend.agents.scout import ScoutAgent, DEFAULT
from backend.agents.quiz_builder import QuizBuilderAgent, ReviewDeckAgent
from backend.agents.verifier import AuditVerifierAgent
from .registry import actor, enroll, card
from .audit import log
from .discovery import discover
from .leases import issue, gate
from .trust import settle, recalc
from .proof import seal, inspect_proof

STEPS = [
    (
        "ScoutAgent",
        "source_extraction",
        "read:curriculum_docs",
        Brief,
        Facts,
        "Extract concepts and source quotes",
    ),
    (
        "QuizBuilderAgent",
        "rubric_synthesis",
        "write:draft_quiz",
        Facts,
        Quiz,
        "Build five cited questions",
    ),
    (
        "AuditVerifierAgent",
        "fact_verification",
        "verify:quiz_bundle",
        Bundle,
        Verdict,
        "Check evidence and answers",
    ),
]


def skill(step):
    _, tag, _, inp, out, _ = step
    return Skill(
        tag=tag,
        input_schema=inp.model_json_schema(),
        output_schema=out.model_json_schema(),
    )


def seed(s):
    with s.transaction():
        if s.rows():
            return
        enroll(
            s,
            "Orchestrator",
            "mesh",
            anchor=True,
            description="Delegate work and sign receipts",
        )
        for step, owner in zip(STEPS, ["atlas", "lumen", "prism"]):
            enroll(s, step[0], owner, [skill(step)], [step[2]], True, step[-1])
        alternate = skill(STEPS[1]).model_copy(update={"tag": "quiz_design"})
        enroll(s, "ReviewDeckAgent", "cedar", [alternate], [STEPS[1][2]], True,
               "Build a review deck from the last five source facts")
        recalc(s)


def execute(index, builder, brief, outputs):
    if index == 0:
        packet = ScoutAgent.run(brief)
        extracted = Facts.model_validate(packet)
        evidence = {
            f["source_quote_id"]: (f["concept"], f["definition"])
            for f in extracted.facts
        }
        expected = {
            ref: tuple(part.strip() for part in line.split("|", 1))
            for ref, line in brief.passages.items()
        }
        valid = (
            extracted.topic == brief.topic
            and len(extracted.facts) == len(expected)
            and evidence == expected
        )
        return packet, [] if valid else ["SOURCE_MISMATCH"]
    if index == 1:
        quiz = builder.run(outputs[0])
        return quiz, AuditVerifierAgent.run(outputs[0], quiz)["errors"]
    verdict = AuditVerifierAgent.run(*outputs)
    return verdict, verdict["errors"]


def pipeline(s, brief=DEFAULT, delay=0, *, builders=None):
    # Bind implementations to registered identities. Only the lab adds test workers.
    implementations = {
        s.named("QuizBuilderAgent"): QuizBuilderAgent,
        s.named("ReviewDeckAgent"): ReviewDeckAgent,
        **(builders or {}),
    }
    task = uuid4().hex
    requester = s.named("Orchestrator")
    outputs = []
    receipts = []
    keys = {requester: card(s, requester).public_key_b64}
    log(s, "Task started", task=task, topic=brief.topic)
    for index, (_, tag, scope, *_) in enumerate(STEPS):
        failed = set()
        while True:
            # Keep the explanation even when all candidates are rejected.
            with s.lock:
                worker = discover(s, tag, scope, failed)
            with s.transaction():
                name = card(s, worker).name
                signer = actor(s, worker)
                lease = issue(s, task, tag, requester, worker, [scope])
                context = dict(
                    lease_id=lease.lease_id, task_id=task, subtask_id=tag, scope=scope
                )
                gate(s, lease, signer.envelope("bid", **context), "bid", scope)
            # No transaction across computation. Human controls can interrupt here.
            if delay:
                time.sleep(delay)
            with s.transaction():
                gate(s, lease, signer.envelope("execute", **context), "execute", scope)
            artifact, errors = execute(index, implementations.get(worker), brief, outputs)
            with s.transaction():
                env = signer.envelope(
                    "submit", **context, status="completed", artifact=artifact
                )
                gate(s, lease, env, "submit", scope)
                s.sql("UPDATE leases SET revoked=1 WHERE id=?", (lease.lease_id,))
                log(s, "Artifact", worker=name, submission=env.model_dump())
                log(s, "Verification", worker=name, passed=not errors, errors=errors)
                receipt = settle(s, task, tag, requester, worker, artifact, not errors)
                recalc(s)
                if errors:
                    failed.add(worker)
                    log(s, "Failover", worker=name, reason=errors)
                else:
                    receipts.append(receipt)
                    keys[worker] = card(s, worker).public_key_b64
                    outputs.append(artifact)
                    break
    with s.transaction():
        if card(s, requester).status != "active":
            raise ValueError("INACTIVE_OR_MISMATCH")
        result = seal(actor(s, requester), brief, outputs, receipts, keys)
        proof = inspect_proof(result, requester)
        if not proof["valid"]:
            raise ValueError(proof["reason"])
        s.sql("INSERT INTO proofs VALUES(?,?)", (task, json.dumps(result)))
        log(s, "Task completed", task=task, proof=proof)
    return result
