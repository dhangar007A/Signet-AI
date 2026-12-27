import base64
import time
from uuid import uuid4
from backend.core.crypto import Ed25519PrivateKey, did, sign, unsigned
from backend.models import AgentCard, SignedEnvelope


class BaseAgent:
    def __init__(self, secret=None):
        self.key = (
            Ed25519PrivateKey.from_private_bytes(secret)
            if secret
            else Ed25519PrivateKey.generate()
        )
        self.public = self.key.public_key().public_bytes_raw()
        self.id = did(self.public)

    def card(self, **fields):
        card = AgentCard(
            agent_id=self.id,
            public_key_b64=base64.b64encode(self.public).decode(),
            **fields
        )
        card.signature = sign(self.key, unsigned(card))
        return card

    def envelope(self, action, **data):
        env = SignedEnvelope(
            agent_id=self.id,
            payload=dict(action=action, **data),
            timestamp=int(time.time()),
            nonce=uuid4().hex,
        )
        env.signature = sign(self.key, unsigned(env))
        return env
