from uuid import uuid4
import time
from backend.models import Lease
from .registry import actor, card, check
from .crypto import sign, verify, unsigned
from .audit import log


def issue(s, task, step, grantor, worker, required):
    a, b = card(s, grantor), card(s, worker)
    scope = sorted(set(required) & set(b.allowed_permissions))
    if (
        a.status != "active"
        or b.status != "active"
        or not scope
        or set(scope) != set(required)
    ):
        raise ValueError("GRANT_DENIED")
    lease = Lease(
        lease_id=uuid4().hex,
        task_id=task,
        subtask_id=step,
        grantor_id=grantor,
        grantee_id=worker,
        allowed_scope=scope,
        expires_at=int(time.time()) + 120,
    )
    lease.signature = sign(actor(s, grantor).key, unsigned(lease))
    s.sql(
        "INSERT INTO leases VALUES(?,?,?,?,0)",
        (lease.lease_id, worker, grantor, lease.model_dump_json()),
    )
    log(s, "Lease granted", worker=b.name, lease=lease.model_dump())
    return lease


def gate(s, lease, env, action, scope):
    data = check(s, env, action)
    grantor = card(s, lease.grantor_id)
    verify(grantor.public_key_b64, unsigned(lease), lease.signature)
    row = s.sql("SELECT * FROM leases WHERE id=?", (lease.lease_id,)).fetchone()
    if (
        not row
        or row["revoked"]
        or lease.revoked
        or row["token"] != lease.model_dump_json()
        or grantor.status != "active"
        or time.time() >= lease.expires_at
        or env.agent_id != lease.grantee_id
        or data.get("lease_id") != lease.lease_id
        or data.get("task_id") != lease.task_id
        or data.get("subtask_id") != lease.subtask_id
        or data.get("scope") != scope
        or scope not in lease.allowed_scope
        or scope not in card(s, env.agent_id).allowed_permissions
    ):
        raise ValueError("LEASE_DENIED")
    return data
