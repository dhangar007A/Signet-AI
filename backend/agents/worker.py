"""One local worker per identity. The wire format is newline-delimited JSON."""
import base64
import json
import os
import sys
import time

from backend.agents.base import BaseAgent
from backend.agents.scout import ScoutAgent
from backend.agents.quiz_builder import QuizBuilderAgent, ReviewDeckAgent
from backend.agents.verifier import AuditVerifierAgent
from backend.agents.bad_agents import LazySaboteur
from backend.core.crypto import digest, sign
from backend.models import Brief


def send(value):
    print(json.dumps(value, allow_nan=False), flush=True)


def main():
    init = json.loads(sys.stdin.readline())
    agent = BaseAgent(base64.b64decode(init["key"]))
    role = init["role"]
    handlers = {
        "ScoutAgent": ScoutAgent,
        "QuizBuilderAgent": QuizBuilderAgent,
        "ReviewDeckAgent": ReviewDeckAgent,
        "AuditVerifierAgent": AuditVerifierAgent,
        "faulty": LazySaboteur,
    }
    handler = handlers[role]
    proposal = context = artifact = None
    for line in sys.stdin:
        request = json.loads(line)
        op = request["op"]
        if op == "bid":
            proposal = request["job"]
            confidence = (1 + request["successes"]) / (2 + request["attempts"])
            send(agent.envelope("bid", **proposal, confidence=confidence,
                                pid=os.getpid()).model_dump())
        elif op == "execute":
            context = request["context"]
            if any(context.get(k) != v for k, v in proposal.items()):
                return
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
            artifact = handler.run(*inputs)
            if handler is LazySaboteur:
                for i in range(1, init["citations"]):
                    artifact["questions"].append({"source_quote_id": f"FAKE-{i}", "answer": 99})
            send(agent.envelope("submit", **context, status="completed", artifact=artifact).model_dump())
        elif op == "receipt":
            body = request["body"]
            if (artifact is None or body["worker"] != agent.id
                    or body["artifact_hash"] != digest(artifact)
                    or any(body[k] != context[k] for k in ("task_id", "subtask_id", "requester"))):
                return
            send(sign(agent.key, body))
            artifact = None
        else:
            return


if __name__ == "__main__":
    main()
