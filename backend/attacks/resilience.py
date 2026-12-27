from copy import deepcopy
from backend.core.audit import events, log
from backend.core.orchestrator import pipeline, STEPS
from backend.core.leases import issue, gate
from backend.core.registry import actor
from backend.core.proof import inspect_proof
from .comparison import compare


def scope_probe(s, options):
    worker = s.named("ScoutAgent")
    scope = STEPS[0][2]
    lease = issue(s, "scope-test", "extract", s.named("Orchestrator"), worker, [scope])
    requested = STEPS[1][2]
    env = actor(s, worker).envelope(
        "execute",
        lease_id=lease.lease_id,
        task_id="scope-test",
        subtask_id="extract",
        scope=requested,
    )
    try:
        gate(s, lease, env, "execute", requested)
    except ValueError as exc:
        if str(exc) != "LEASE_DENIED":
            raise
        log(s, "Attack blocked", reason=str(exc), granted=scope, requested=requested)
        return dict(
            attempt="Use a signed read lease to write a quiz.",
            response="Scope mismatch. No write occurred.",
            codes=[str(exc)],
            comparison=compare(
                [env],
                lambda x: x.agent_id == worker,
                1,
                "Writes allowed",
                "Check only the worker identity.",
            ),
        )
    raise RuntimeError("Scope escalation accepted")


def changed_packet(s, options):
    result = pipeline(s)
    edited = deepcopy(result)
    q = edited["quiz"]["questions"][0]
    q["answer"] = (q["answer"] + 1) % 4
    verdict = inspect_proof(edited, s.named("Orchestrator"))
    if verdict.get("reason") != "ARTIFACT_CHANGED":
        raise RuntimeError("Changed answer went undetected")
    log(s, "Attack blocked", **verdict)
    return dict(
        attempt="Modify one answer after the final audit.",
        response="Receipt mismatch at "
        + verdict["stage"]
        + ". The sealed packet is unchanged.",
        codes=[verdict["reason"]],
        comparison=compare(
            [edited],
            lambda x: x["audit"]["passed"],
            1,
            "Modified packets accepted",
            "Read the stored audit flag.",
        ),
    )


def process_failure(s, options):
    worker = s.named("QuizBuilderAgent")
    failures = []
    runs = []
    for i in range(1, 4):
        inject = i % options.every == 0
        result = pipeline(s, faults={worker: options.fault} if inject else {})
        trace = events(s)
        failed = [
            e
            for e in trace
            if e["kind"] == "Failover" and e["data"]["task"] == result["task_id"]
        ]
        if len(failed) != int(inject) or not result["audit"]["passed"]:
            raise RuntimeError("Unexpected recovery outcome")
        if failed:
            failures.append(trace[-1]["timestamp"] - failed[0]["timestamp"])
        runs.append(
            dict(
                task=result["task_id"],
                injected=inject,
                recovered=bool(failed),
                builder=s.get(result["receipts"][1]["worker"])["name"],
            )
        )
    return dict(
        attempt=f"Simulate a {options.fault} every {options.every} job(s) across three runs.",
        response=f"{len(failures)} interrupted jobs recovered. All three proofs verified.",
        codes=[e["data"]["reason"][0] for e in events(s) if e["kind"] == "Failover"],
        runs=runs,
        recovery_ms=failures,
        comparison=compare(
            [x for x in runs if x["injected"]],
            lambda x: x["injected"],
            len(failures),
            "Jobs lost",
            "Abandon the job when the first worker stops.",
        ),
    )


EXTRAS = {
    "scope": scope_probe,
    "tamper": changed_packet,
    "worker_failure": process_failure,
}
