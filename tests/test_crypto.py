import time
import pytest
from backend.core.registry import actor, card, check, control, register
from backend.core.crypto import sign, verify, unsigned
from backend.agents.base import BaseAgent
from backend.core.leases import gate, issue
from backend.core.audit import verify_chain


def test_card_and_nonce(s):
    scout = actor(s, s.named("ScoutAgent"))
    profile = card(s, scout.id)
    assert profile.agent_id.startswith("did:key:z6Mk")
    verify(profile.public_key_b64, unsigned(profile), profile.signature)
    msg = scout.envelope("bid")
    check(s, msg, "bid")
    with pytest.raises(ValueError, match="REPLAY"):
        check(s, msg, "bid")
    msg.payload["amount"] = 12
    with pytest.raises(ValueError, match="INVALID_SIGNATURE"):
        check(s, msg, "bid")


@pytest.mark.parametrize("offset", [-301, 302])
def test_clock(s, offset):
    scout = actor(s, s.named("ScoutAgent"))
    msg = scout.envelope("bid")
    msg.timestamp += offset
    msg.signature = sign(scout.key, unsigned(msg))
    with pytest.raises(ValueError, match="STALE"):
        check(s, msg, "bid")


def test_anchor(s):
    a = BaseAgent()
    c = a.card(
        name="new",
        owner_id="claim",
        description="",
        capabilities=[],
        allowed_permissions=[],
        is_seed_anchor=True,
    )
    with pytest.raises(ValueError, match="RESERVED"):
        register(s, a, a.envelope("register", card=c.model_dump()))


def test_lease(s, monkeypatch):
    scout = actor(s, s.named("ScoutAgent"))
    scope = "read:curriculum_docs"
    lease = issue(s, "T", "S", s.named("Orchestrator"), scout.id, [scope])

    def use(permission=scope):
        env = scout.envelope(
            "execute",
            lease_id=lease.lease_id,
            task_id="T",
            subtask_id="S",
            scope=permission,
        )
        gate(s, lease, env, "execute", permission)

    use()
    with pytest.raises(ValueError, match="LEASE_DENIED"):
        use("write:draft_quiz")
    with monkeypatch.context() as m:
        m.setattr(time, "time", lambda: lease.expires_at)
        with pytest.raises(ValueError, match="LEASE_DENIED"):
            use()
    control(s, scout.id, "pause")
    control(s, scout.id, "resume")
    with pytest.raises(ValueError, match="LEASE_DENIED"):
        use()


def test_chain(s):
    import sqlite3

    assert verify_chain(s)["valid"]
    with pytest.raises(sqlite3.IntegrityError):
        s.sql("DELETE FROM audit")
    s.sql("DROP TRIGGER immutable_update")
    s.sql("UPDATE audit SET body='{}' WHERE id=2")
    assert verify_chain(s) == dict(valid=False, first_invalid=2)
