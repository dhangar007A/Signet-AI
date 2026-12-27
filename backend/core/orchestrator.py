import time
import json
from contextlib import ExitStack
from uuid import uuid4
from backend.models import Skill, Brief, Facts, Quiz, Bundle, Verdict
from backend.agents.scout import DEFAULT
from backend.agents.verifier import AuditVerifierAgent
from backend.agents.grading import Submission, GRADE_STEPS, grade_errors
from .registry import actor, enroll, card, check
from .runtime import Worker, WorkerFault
from .crypto import digest
from .audit import log
from .discovery import discover
from .leases import issue, gate
from .trust import delivery, commit_receipt, body, recalc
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


def seed(s, steps=STEPS):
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
        for step, owner in zip(steps, ["atlas", "lumen", "prism"]):
            enroll(s, step[0], owner, [skill(step)], [step[2]], True, step[-1])
        if steps is GRADE_STEPS:
            enroll(
                s,
                "BackupEvaluator",
                "cedar",
                [skill(steps[1])],
                [steps[1][2]],
                True,
                "Independently rescore a rejected delivery",
            )
            recalc(s)
            return
        alternate = skill(STEPS[1]).model_copy(update={"tag": "quiz_design"})
        enroll(
            s,
            "ReviewDeckAgent",
            "cedar",
            [alternate],
            [STEPS[1][2]],
            True,
            "Build a review deck from the last five source facts",
        )
        recalc(s)


def execute(process, index, inputs, grading=False):
    env = process.request("work", inputs=inputs)
    artifact = env.payload["artifact"]
    if grading:
        return env, grade_errors(index, inputs, artifact)
    if index == 0:
        extracted = Facts.model_validate(artifact)
        evidence = {
            f["source_quote_id"]: (f["concept"], f["definition"])
            for f in extracted.facts
        }
        expected = {
            ref: tuple(part.strip() for part in line.split("|", 1))
            for ref, line in inputs[0]["passages"].items()
        }
        valid = (
            extracted.topic == inputs[0]["topic"]
            and len(extracted.facts) == len(expected)
            and evidence == expected
        )
        errors = [] if valid else ["SOURCE_MISMATCH"]
    elif index == 1:
        errors = AuditVerifierAgent.run(inputs[0], artifact)["errors"]
    else:
        expected = AuditVerifierAgent.run(*inputs)
        errors = (
            [] if artifact == expected and expected["passed"] else ["INVALID_AUDIT"]
        )
    return env, errors


def pipeline(
    s, brief=DEFAULT, delay=0, *, faulty=None, faults=None, citations=1, task=None
):
    with ExitStack() as stack:
        task = task or uuid4().hex
        requester = s.named("Orchestrator")
        outputs, receipts = [], []
        keys = {requester: card(s, requester).public_key_b64}
        processes = {}
        log(s, "Task started", task=task, topic=brief.topic)

        grading = isinstance(brief, Submission)
        for index, (_, tag, scope, *_) in enumerate(GRADE_STEPS if grading else STEPS):
            inputs = outputs.copy() if index else [brief.model_dump()]
            job = dict(
                task_id=task,
                subtask_id=tag,
                scope=scope,
                requester=requester,
                input_hash=digest(inputs),
            )

            def solicit(profile, successes, attempts):
                worker = profile.agent_id
                try:
                    if worker not in processes:
                        with s.lock:
                            key = s.get(worker)["secret"]
                            if key is None:
                                key = dict(directory=s.key_dir, identity=worker)
                        role = "faulty" if worker == faulty else profile.name
                        proc = Worker(key, role, (faults or {}).get(worker), citations)
                        stack.callback(proc.close)
                        processes[worker] = proc
                    proc = processes[worker]
                    bid = proc.request(
                        "bid", job=job, successes=successes, attempts=attempts
                    )
                    with s.lock:
                        data = check(s, bid, "bid")
                        if (
                            bid.agent_id != worker
                            or data.get("pid") != proc.process.pid
                            or data.get("confidence")
                            != (1 + successes) / (2 + attempts)
                            or any(data.get(k) != v for k, v in job.items())
                        ):
                            raise ValueError("BID_MISMATCH")
                        log(
                            s,
                            "Signed proposal",
                            worker=profile.name,
                            envelope=bid.model_dump(),
                        )
                    return dict(
                        pid=data["pid"],
                        confidence=data["confidence"],
                        attempts=attempts,
                    )
                except (WorkerFault, ValueError, OSError) as exc:
                    log(s, "Bid declined", worker=profile.name, reason=str(exc))
                    return None

            failed = set()
            while True:
                worker = discover(s, tag, scope, failed, solicit=solicit)
                process = processes[worker]
                with s.transaction():
                    name = card(s, worker).name
                    lease = issue(s, task, tag, requester, worker, [scope])
                try:
                    if delay:
                        time.sleep(delay)
                    intent = process.request(
                        "execute",
                        context=dict(**job, lease_id=lease.lease_id),
                        issuer=keys[requester],
                        token=lease.model_dump(),
                    )
                    with s.transaction():
                        gate(s, lease, intent, "execute", scope)
                    env, errors = execute(process, index, inputs, grading)
                    artifact = env.payload["artifact"]
                    receipt = delivery(
                        task, tag, requester, worker, artifact, not errors
                    )
                    receipt.worker_signature = process.request(
                        "receipt", body=body(receipt)
                    )
                except WorkerFault as exc:
                    with s.transaction():
                        s.sql(
                            "UPDATE leases SET revoked=1 WHERE id=?", (lease.lease_id,)
                        )
                        if card(s, worker).status != "active":
                            raise ValueError("INACTIVE_OR_MISMATCH")
                        log(s, "Failover", worker=name, reason=[str(exc)], task=task)
                    failed.add(worker)
                    continue

                with s.transaction():
                    gate(s, lease, env, "submit", scope)
                    if any(env.payload.get(k) != v for k, v in job.items()):
                        raise ValueError("INPUT_MISMATCH")
                    s.sql("UPDATE leases SET revoked=1 WHERE id=?", (lease.lease_id,))
                    log(s, "Artifact", worker=name, submission=env.model_dump())
                    log(
                        s, "Verification", worker=name, passed=not errors, errors=errors
                    )
                    commit_receipt(s, receipt)
                    recalc(s)
                    if errors:
                        failed.add(worker)
                        log(s, "Failover", worker=name, reason=errors, task=task)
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
