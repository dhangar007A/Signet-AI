"""A portable quiz with independent verification. No database or signing keys needed."""

import base64
from typing import Literal
from backend.models import Brief, Receipt, Record
from backend.agents.verifier import AuditVerifierAgent
from .crypto import did, digest, sign, unsigned, verify

STAGES = ("source_extraction", "rubric_synthesis", "fact_verification")


class Proof(Record):
    format: Literal["signet.study.v1"] = "signet.study.v1"
    task_id: str
    brief: Brief
    packet: dict
    quiz: dict
    audit: dict
    coordinator: str
    keys: dict[str, str]
    receipts: list[Receipt]
    signature: str = ""


def seal(coordinator, brief, outputs, receipts, keys):
    proof = Proof(
        task_id=receipts[0].task_id,
        brief=brief,
        packet=outputs[0],
        quiz=outputs[1],
        audit=outputs[2],
        coordinator=coordinator.id,
        keys=keys,
        receipts=receipts,
    )
    proof.signature = sign(coordinator.key, unsigned(proof))
    return proof.model_dump()


def inspect_proof(data, expected_coordinator):
    """Verify the pinned issuer, three deliveries and the educational contract."""
    try:
        proof = Proof.model_validate(data)
        if proof.coordinator != expected_coordinator:
            return failure("UNTRUSTED_COORDINATOR")
        for identity, public in proof.keys.items():
            if identity != did(base64.b64decode(public, validate=True)):
                return failure("DID_MISMATCH")

        issuer = proof.keys[proof.coordinator]
        workers = {r.worker for r in proof.receipts}
        if (
            len(proof.receipts) != 3
            or len(workers) != 3
            or proof.coordinator in workers
            or set(proof.keys) != workers | {proof.coordinator}
            or len({r.task_receipt_id for r in proof.receipts}) != 3
        ):
            return failure("INVALID_PARTICIPANTS")
        outputs = (proof.packet, proof.quiz, proof.audit)
        for role, artifact, receipt in zip(STAGES, outputs, proof.receipts):
            if (
                receipt.task_id != proof.task_id
                or receipt.requester != proof.coordinator
                or receipt.subtask_id != role
                or not receipt.verified
            ):
                return failure("INVALID_RECEIPT", role)
            if digest(artifact) != receipt.artifact_hash:
                return failure("ARTIFACT_CHANGED", role)
            body = receipt.model_dump(
                exclude={"requester_signature", "worker_signature"}
            )
            verify(issuer, body, receipt.requester_signature)
            verify(proof.keys[receipt.worker], body, receipt.worker_signature)

        verify(issuer, unsigned(proof), proof.signature)
        # JSON key order may change during transport. Compare facts by citation ID.
        expected = {ref:tuple(part.strip() for part in text.split("|",1))
                    for ref,text in proof.brief.passages.items()}
        facts = proof.packet["facts"]
        extracted = {f["source_quote_id"]:(f["concept"],f["definition"]) for f in facts}
        if (proof.packet["topic"] != proof.brief.topic or len(facts) != len(expected)
                or extracted != expected):
            return failure("SOURCE_MISMATCH")
        verdict = AuditVerifierAgent.run(proof.packet, proof.quiz)
        if not verdict["passed"] or verdict != proof.audit:
            return failure("QUIZ_FAILED")
        return dict(
            valid=True,
            task_id=proof.task_id,
            signatures=7,
            receipts=3,
            questions=5,
            fingerprint=digest(data),
        )
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
        return failure("INVALID_PROOF_OR_SIGNATURE")


def failure(reason, stage=None):
    return dict(valid=False, reason=reason, stage=stage)
