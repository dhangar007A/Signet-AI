"""A disposable identity signs only synthetic lab quizzes, never live submissions."""

from copy import deepcopy
from typing import Literal
from pydantic import Field
from backend.models import Record
from backend.agents.base import BaseAgent
from backend.agents.scout import ScoutAgent, DEFAULT
from backend.agents.quiz_builder import QuizBuilderAgent
from backend.agents.verifier import AuditVerifierAgent
from backend.core.crypto import verify, unsigned
from base64 import b64encode


class Challenge(Record):
    case: Literal[
        "valid", "wrong_answer", "wrong_source", "misleading", "edited", "signed_wrong"
    ]
    question: int = Field(default=1, ge=1, le=5)


def challenge(case):
    packet = ScoutAgent.run(DEFAULT)
    quiz = QuizBuilderAgent.run(packet)
    i = case.question - 1
    q = quiz["questions"][i]
    original = deepcopy(q)
    if case.case == "signed_wrong":
        q["answer"] = (q["answer"] + 1) % 4
    if case.case == "wrong_source":
        q["source_quote_id"] = quiz["questions"][(i + 1) % 5]["source_quote_id"]
    if case.case == "misleading":
        q["explanation"] += " This is always true in every system."
    signer = BaseAgent()
    env = signer.envelope("submit", artifact=quiz)
    if case.case == "edited":
        env.payload["artifact"]["questions"][i]["options"].reverse()
    if case.case == "wrong_answer":
        # Simulate an intermediary changing a previously signed answer.
        env.payload["artifact"]["questions"][i]["answer"] = (original["answer"] + 1) % 4
    try:
        verify(b64encode(signer.public).decode(), unsigned(env), env.signature)
        authentic = True
    except ValueError:
        authentic = False
    actual = env.payload["artifact"]
    verdict = AuditVerifierAgent.run(packet, actual)
    return dict(
        authentic=authentic,
        correct=verdict["passed"],
        accepted=authentic and verdict["passed"],
        errors=verdict["errors"],
        source=DEFAULT.passages[original["source_quote_id"]],
        submitted=actual["questions"][i],
        original=original,
    )
