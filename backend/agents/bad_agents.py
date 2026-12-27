from .base import BaseAgent
from backend.core.crypto import sign, unsigned


class ShadowSpoofer(BaseAgent):
    def forge(self, victim, action):
        env = self.envelope(action, artifact={"claim": "forged"})
        env.agent_id = victim
        env.signature = sign(self.key, unsigned(env))
        return env


class LazySaboteur:
    @staticmethod
    def run(packet):
        return {
            "questions": [{"source_quote_id": "FAKE-999", "answer": 99}],
            "checksum": "invented",
        }
