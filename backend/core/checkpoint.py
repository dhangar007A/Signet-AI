"""A saved, signed head commits to an exact prefix even as new events arrive."""

import json
from typing import Literal
from backend.models import Record
from .audit import verify_chain
from .registry import actor, card
from .crypto import sign, verify, unsigned


class Checkpoint(Record):
    format: Literal["signet.checkpoint.v1"]
    coordinator: str
    count: int
    head: str
    signature: str = ""


def create_checkpoint(s):
    chain = verify_chain(s)
    if not chain["valid"]:
        raise ValueError("BROKEN_CHAIN")
    issuer = s.named("Orchestrator")
    if card(s, issuer).status != "active":
        raise ValueError("INACTIVE_COORDINATOR")
    checkpoint = Checkpoint(
        format="signet.checkpoint.v1",
        coordinator=issuer,
        count=chain["count"],
        head=chain["head"],
    )
    checkpoint.signature = sign(actor(s, issuer).key, unsigned(checkpoint))
    return checkpoint


def compare_checkpoint(s, checkpoint):
    issuer = s.named("Orchestrator")
    if checkpoint.coordinator != issuer:
        return dict(valid=False, reason="UNKNOWN_ISSUER")
    try:
        verify(
            card(s, issuer).public_key_b64, unsigned(checkpoint), checkpoint.signature
        )
    except ValueError:
        return dict(valid=False, reason="INVALID_SIGNATURE")
    chain = verify_chain(s)
    if not chain["valid"]:
        return chain
    row = s.sql("SELECT body FROM audit WHERE id=?", (checkpoint.count,)).fetchone()
    if not row or json.loads(row[0])["event_hash"] != checkpoint.head:
        return dict(valid=False, reason="PREFIX_CHANGED_OR_TRUNCATED")
    return dict(
        valid=True,
        checked=checkpoint.count,
        new_events=chain["count"] - checkpoint.count,
    )
