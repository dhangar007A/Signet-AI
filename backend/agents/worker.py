"""One local worker per identity. The wire format is newline-delimited JSON."""

import base64
import json
import os
import sys
import time

from backend.agents.base import BaseAgent
from backend.agents.identity import load_worker
from backend.agents.scout import ScoutAgent
from backend.agents.quiz_builder import QuizBuilderAgent, ReviewDeckAgent
from backend.agents.verifier import AuditVerifierAgent
from backend.agents.bad_agents import LazySaboteur
from backend.agents.grading import SubmissionAnalyzer, RubricEvaluator, GradingAuditor
from backend.core.crypto import did, digest, sign, unsigned, verify
from backend.models import Brief, Lease


def validate_grant(job, identity, public, token):
    lease = Lease.model_validate(token)
    verify(public, unsigned(lease), lease.signature)
    if (
        did(base64.b64decode(public, validate=True)) != job["requester"]
        or lease.grantor_id != job["requester"]
        or lease.grantee_id != identity
        or lease.task_id != job["task_id"]
        or lease.subtask_id != job["subtask_id"]
        or lease.lease_id != job["lease_id"]
        or lease.revoked
        or lease.expires_at <= time.time()
        or lease.allowed_scope != [job["scope"]]
    ):
        raise ValueError("WORKER_GRANT_MISMATCH")


def send(value):
    print(json.dumps(value, allow_nan=False), flush=True)


def main():
    init = json.loads(sys.stdin.readline())
    key = init["key"]
    agent = (
        load_worker(**key)
        if isinstance(key, dict)
        else BaseAgent(base64.b64decode(key))
    )
    role = init["role"]
    handlers = {
        "ScoutAgent": ScoutAgent,
        "QuizBuilderAgent": QuizBuilderAgent,
        "ReviewDeckAgent": ReviewDeckAgent,
        "AuditVerifierAgent": AuditVerifierAgent,
        "faulty": LazySaboteur,
        "SubmissionAnalyzer": SubmissionAnalyzer,
        "RubricEvaluator": RubricEvaluator,
        "GradingAuditor": GradingAuditor,
        "BackupEvaluator": RubricEvaluator,
    }
    handler = handlers[role]
    proposal = context = artifact = None
    for line in sys.stdin:
        request = json.loads(line)
        op = request["op"]
        if op == "bid":
            proposal = request["job"]
            confidence = (1 + request["successes"]) / (2 + request["attempts"])
            send(
                agent.envelope(
                    "bid", **proposal, confidence=confidence, pid=os.getpid()
                ).model_dump()
            )
        elif op == "execute":
            context = request["context"]
            if any(context.get(k) != v for k, v in proposal.items()):
                return
            validate_grant(context, agent.id, request["issuer"], request["token"])
            send(agent.envelope("execute", **context).model_dump())
        elif op == "work":
            if context is None:
                return
            if init["fault"] == "crash":
                return
            if init["fault"] == "timeout":
                time.sleep(15)
            inputs = request["inputs"]
            if digest(inputs) != context["input_hash"]:
                return
            if handler is ScoutAgent:
                inputs = [Brief.model_validate(inputs[0])]
            try:
                artifact = handler.run(*inputs)
            except ValueError:
                send({"error": "Invalid worker input"})
                return
            if init["fault"] == "misgrade":
                artifact["marks"][0] = (
                    0 if artifact["marks"][0] else inputs[0]["responses"][0]["weight"]
                )
                artifact["earned"] = sum(artifact["marks"])
            if handler is LazySaboteur:
                for i in range(1, init["citations"]):
                    artifact["questions"].append(
                        {"source_quote_id": f"FAKE-{i}", "answer": 99}
                    )
            send(
                agent.envelope(
                    "submit", **context, status="completed", artifact=artifact
                ).model_dump()
            )
        elif op == "receipt":
            body = request["body"]
            if (
                artifact is None
                or body["worker"] != agent.id
                or body["artifact_hash"] != digest(artifact)
                or any(
                    body[k] != context[k]
                    for k in ("task_id", "subtask_id", "requester")
                )
            ):
                return
            send(sign(agent.key, body))
            artifact = None
        else:
            return


if __name__ == "__main__":
    main()
