from collections import Counter
from uuid import uuid4
from backend.models import Receipt
from backend.config import MIN_TRUST
from .crypto import digest, sign, verify
from .registry import actor, card, check, control
from .audit import log


def body(receipt):
    return receipt.model_dump(exclude={"requester_signature", "worker_signature"})


def delivery(task, step, requester, worker, artifact, passed):
    return Receipt(
        task_receipt_id=uuid4().hex,
        task_id=task,
        subtask_id=step,
        requester=requester,
        worker=worker,
        artifact_hash=digest(artifact),
        verified=passed,
    )


def settle(s, task, step, requester, worker, artifact, passed):
    """Fixture issuer for lab history. Live work is signed inside each worker."""
    receipt = delivery(task, step, requester, worker, artifact, passed)
    receipt.worker_signature = sign(actor(s, worker).key, body(receipt))
    return commit_receipt(s, receipt)


def commit_receipt(s, receipt):
    requester, worker = receipt.requester, receipt.worker
    if any(card(s, i).status != "active" for i in (requester, worker)):
        raise ValueError("INACTIVE_OR_MISMATCH")
    verify(card(s, worker).public_key_b64, body(receipt), receipt.worker_signature)
    receipt.requester_signature = sign(actor(s, requester).key, body(receipt))
    s.sql(
        "INSERT INTO receipts(id,body) VALUES(?,?)",
        (receipt.task_receipt_id, receipt.model_dump_json()),
    )
    log(s, "Bilateral receipt", receipt=receipt.model_dump())
    env = actor(s, requester).envelope(
        "review",
        task_receipt_id=receipt.task_receipt_id,
        target=worker,
        rating=5 if receipt.verified else 1,
    )
    review(s, env)
    return receipt


def review(s, env):
    data = check(s, env, "review")
    row = s.sql(
        "SELECT body FROM receipts WHERE id=? AND envelope IS NULL",
        (data.get("task_receipt_id"),),
    ).fetchone()
    if not row:
        raise ValueError("MISSING_VALID_RECEIPT")
    r = Receipt.model_validate_json(row[0])
    if (
        r.requester != env.agent_id
        or r.worker != data.get("target")
        or r.task_receipt_id != data.get("task_receipt_id")
        or data.get("rating") != (5 if r.verified else 1)
    ):
        raise ValueError("MISSING_VALID_RECEIPT")
    a, b = card(s, r.requester), card(s, r.worker)
    verify(a.public_key_b64, body(r), r.requester_signature)
    verify(b.public_key_b64, body(r), r.worker_signature)
    weight = int(a.owner_id != b.owner_id)
    if not weight:
        log(s, "Alert", reason="Same owner", reviewer=a.name, worker=b.name, weight=0)
    if not s.sql(
        "UPDATE receipts SET envelope=?,weight=? WHERE id=? AND envelope IS NULL",
        (env.model_dump_json(), weight, r.task_receipt_id),
    ).rowcount:
        raise ValueError("MISSING_VALID_RECEIPT")
    if not r.verified:
        s.sql("UPDATE agents SET strikes=strikes+1 WHERE id=?", (r.worker,))


def records(s):
    for row in s.sql("SELECT body,weight FROM receipts WHERE envelope IS NOT NULL"):
        yield Receipt.model_validate_json(row[0]), row[1]


def eigen(ids, anchors, edges, *, explain=None):
    p = {i: int(i in anchors) / len(anchors) for i in ids}
    C = {}
    for i in ids:
        row = {j: max(0, edges.get((i, j), 0)) for j in ids}
        total = sum(row.values())
        C[i] = {j: v / total for j, v in row.items()} if total else p
    t = p
    for iteration in range(1, 201):
        nxt = {j: 0.8 * sum(C[i][j] * t[i] for i in ids) + 0.2 * p[j] for j in ids}
        residual = sum(abs(nxt[i] - t[i]) for i in ids)
        if residual < 1e-6:
            if explain is not None:
                explain.update(iterations=iteration, residual=residual, restart=0.2)
                explain["agents"] = {
                    j: dict(
                        seed=0.2 * p[j],
                        incoming=[
                            dict(
                                source=i,
                                local=max(0, edges.get((i, j), 0)),
                                weight=C[i][j],
                                mass=t[i],
                                contribution=0.8 * C[i][j] * t[i],
                            )
                            for i in ids
                            if C[i][j] * t[i] > 0
                        ],
                    )
                    for j in ids
                }
            return nxt
        t = nxt
    raise RuntimeError("EigenTrust failed to converge")


def trust_floor(anchor_count):
    # Only operator-approved anchors count. Creating untrusted accounts cannot lower the floor.
    return min(MIN_TRUST, 0.75 / max(1, anchor_count))


def recalc(s):
    profiles = {row["id"]: card(s, row["id"]) for row in s.rows()}
    anchors = {i for i, a in profiles.items() if a.is_seed_anchor}
    floor = trust_floor(len(anchors))
    edges = Counter()
    for r, w in records(s):
        edges[r.requester, r.worker] += w * (1 if r.verified else -3)
    calculation = {}
    scores = eigen(profiles, anchors, edges, explain=calculation)
    unreachable = [
        profiles[i].name
        for i, v in scores.items()
        if v == 0 and any(b == i and n > 0 for (a, b), n in edges.items())
    ]
    if unreachable:
        log(s, "Alert", reason="No anchor path", agents=unreachable)
    changes = {}
    for i, v in scores.items():
        row = s.get(i)
        changes[row["name"]] = dict(
            before=row["score"], after=v, delta=v - row["score"]
        )
        s.sql("UPDATE agents SET score=? WHERE id=?", (v, i))
        s.sql("INSERT INTO history(agent,score) VALUES(?,?)", (i, v))
        trial_only = profiles[i].allowed_permissions == ["practice:quiz"]
        if ((v < floor and not trial_only) or row["strikes"] >= 2) and profiles[
            i
        ].status in (
            "active",
            "paused",
        ):
            control(s, i, "quarantine", "low trust" if v < floor else "two strikes")
    log(
        s,
        "Trust recalculated",
        floor=floor,
        changes=changes,
        calculation=calculation,
        edges=[
            dict(
                source=profiles[i].name,
                target=profiles[j].name,
                net=n,
                clipped=max(0, n),
            )
            for (i, j), n in edges.items()
        ],
    )
    return changes
