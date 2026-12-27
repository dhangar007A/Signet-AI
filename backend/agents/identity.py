"""Persistent worker keys are generated and opened in child processes only."""

import json
import os
import sys
from pathlib import Path
from backend.agents.base import BaseAgent
from backend.core.crypto import digest, sign, unsigned
from backend.models import AgentCard


def keyfile(directory, identity):
    return Path(directory) / (digest(identity) + ".key")


def load_worker(directory, identity):
    worker = BaseAgent(keyfile(directory, identity).read_bytes())
    if worker.id != identity:
        raise ValueError("WORKER_KEY_MISMATCH")
    return worker


def main():
    request = json.loads(sys.stdin.readline())
    directory = Path(request["directory"])
    if request["op"] == "register":
        worker = BaseAgent()
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        path = keyfile(directory, worker.id)
        with os.fdopen(
            os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb"
        ) as dest:
            dest.write(worker.key.private_bytes_raw())
        profile = worker.card(**request["fields"])
        print(worker.envelope("register", card=profile.model_dump()).model_dump_json())
    elif request["op"] == "status":
        profile = AgentCard.model_validate(request["card"])
        worker = load_worker(directory, profile.agent_id)
        print(sign(worker.key, unsigned(profile)))


if __name__ == "__main__":
    main()
