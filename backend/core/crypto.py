import base64
import hashlib
import json
import sqlite3
import time
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from backend.config import WINDOW


def canonical(obj):
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode()


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def did(public):
    n = int.from_bytes(b"\xed\x01" + public, "big")
    result = ""
    while n:
        n, digit = divmod(n, 58)
        result = (
            "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"[digit] + result
        )
    return "did:key:z" + result


def sign(key, obj):
    return base64.b64encode(key.sign(canonical(obj))).decode()


def verify(public, obj, signature):
    try:
        key = Ed25519PublicKey.from_public_bytes(
            base64.b64decode(public, validate=True)
        )
        key.verify(base64.b64decode(signature, validate=True), canonical(obj))
    except (InvalidSignature, ValueError, TypeError):
        raise ValueError("INVALID_SIGNATURE") from None


def unsigned(record):
    return record.model_dump(exclude={"signature"})


def authenticate(store, env, card, action):
    if card.agent_id != env.agent_id or card.status != "active":
        raise ValueError("INACTIVE_OR_MISMATCH")
    verify(card.public_key_b64, unsigned(env), env.signature)
    now = int(time.time())
    if abs(now - env.timestamp) > WINDOW:
        raise ValueError("STALE_TIMESTAMP")
    if env.payload.get("action") != action:
        raise ValueError("ACTION_MISMATCH")
    store.sql("DELETE FROM nonces WHERE ts < ?", (now - WINDOW,))
    try:
        store.sql(
            "INSERT INTO nonces VALUES(?,?,?)", (env.agent_id, env.nonce, env.timestamp)
        )
    except sqlite3.IntegrityError:
        raise ValueError("REPLAY_DETECTED") from None
