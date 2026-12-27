import time
import base64
from backend.models import AgentCard
from backend.agents.base import BaseAgent
from .crypto import did, verify, unsigned, authenticate, sign
from .audit import log


def card(s, agent):
    profile = AgentCard.model_validate_json(s.get(agent)["card"])
    if agent != profile.agent_id or agent != did(
        base64.b64decode(profile.public_key_b64, validate=True)
    ):
        raise ValueError("DID_MISMATCH")
    verify(profile.public_key_b64, unsigned(profile), profile.signature)
    return profile


def actor(s, agent):
    return BaseAgent(s.get(agent)["secret"])


def check(s, env, action, identity=None):
    try:
        authenticate(s, env, identity or card(s, env.agent_id), action)
    except ValueError as exc:
        log(
            s,
            "Request rejected",
            claimed_id=env.agent_id,
            reason=str(exc),
            action=action,
        )
        raise
    log(s, "Signature verified", agent=env.agent_id, action=action, nonce=env.nonce)
    return env.payload


def register(s, agent, env, *, bootstrap=False):
    profile = AgentCard.model_validate(env.payload["card"])
    if (
        profile.agent_id != did(base64.b64decode(profile.public_key_b64))
        or agent.id != profile.agent_id
    ):
        raise ValueError("DID_MISMATCH")
    if profile.is_seed_anchor and not bootstrap:
        raise ValueError("RESERVED_ANCHOR")
    verify(profile.public_key_b64, unsigned(profile), profile.signature)
    check(s, env, "register", profile)
    s.sql(
        "INSERT INTO agents(id,name,card,secret,created) VALUES(?,?,?,?,?)",
        (
            agent.id,
            profile.name,
            profile.model_dump_json(),
            agent.key.private_bytes_raw(),
            int(time.time()),
        ),
    )
    log(s, "Registered", name=profile.name, did=agent.id, anchor=profile.is_seed_anchor)
    recent = [
        r["name"]
        for r in s.rows()
        if time.time() - r["created"] < 60
        and not AgentCard.model_validate_json(r["card"]).is_seed_anchor
    ]
    if len(recent) == 5:
        log(s, "Alert", reason="Registration burst", agents=recent)


def enroll(
    s,
    name,
    owner,
    skills=(),
    permissions=(),
    anchor=False,
    description="Simulation participant",
):
    agent = BaseAgent()
    profile = agent.card(
        name=name,
        owner_id=owner,
        description=description,
        capabilities=list(skills),
        allowed_permissions=list(permissions),
        is_seed_anchor=anchor,
    )
    register(
        s,
        agent,
        agent.envelope("register", card=profile.model_dump()),
        bootstrap=anchor,
    )
    return agent.id


def control(s, agent, action, reason="human"):
    profile = card(s, agent)
    if profile.status == "revoked":
        raise ValueError("REVOKED")
    if (
        action
        not in {
            "active": {"pause", "kill", "quarantine"},
            "paused": {"resume", "kill", "quarantine"},
            "quarantined": {"release", "kill"},
        }[profile.status]
    ):
        raise ValueError("INVALID_TRANSITION")
    status = {
        "pause": "paused",
        "resume": "active",
        "release": "active",
        "kill": "revoked",
        "quarantine": "quarantined",
    }[action]
    profile.status = status
    profile.signature = sign(actor(s, agent).key, unsigned(profile))
    s.sql("UPDATE agents SET card=? WHERE id=?", (profile.model_dump_json(), agent))
    count = s.sql(
        "UPDATE leases SET revoked=1 WHERE (worker=? OR grantor=?) AND revoked=0",
        (agent, agent),
    ).rowcount
    log(
        s,
        "Control",
        agent=profile.name,
        action=action,
        status=status,
        reason=reason,
        leases_revoked=count,
    )
    return profile
