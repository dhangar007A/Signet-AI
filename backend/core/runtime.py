"""Deadline-bound parent end of a private pipe. No worker receives a database handle."""

import base64
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, TimeoutError

from backend.config import ROOT
from backend.models import SignedEnvelope


class WorkerFault(Exception):
    pass


class Worker:
    def __init__(self, secret, role, fault=None, citations=1):
        self.process = subprocess.Popen(
            [sys.executable, "-m", "backend.agents.worker"],
            cwd=ROOT,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.io = ThreadPoolExecutor(max_workers=1)
        self.fault = fault
        self.write(
            dict(
                key=base64.b64encode(secret).decode(),
                role=role,
                fault=fault,
                citations=citations,
            )
        )

    def write(self, request):
        self.process.stdin.write(json.dumps(request) + "\n")
        self.process.stdin.flush()

    def exchange(self, request):
        self.write(request)
        line = self.process.stdout.readline(2_000_000)
        if not line:
            raise WorkerFault("WORKER_EXITED")
        return json.loads(line)

    def request(self, op, **data):
        # The short timeout is used only for the isolated slow-worker demonstration.
        timeout = 0.25 if op == "work" and self.fault == "timeout" else 8
        future = self.io.submit(self.exchange, dict(op=op, **data))
        try:
            result = future.result(timeout=timeout)
            return result if op == "receipt" else SignedEnvelope.model_validate(result)
        except TimeoutError:
            self.process.kill()
            raise WorkerFault("WORKER_TIMEOUT") from None
        except (OSError, ValueError):
            raise WorkerFault("WORKER_PROTOCOL_ERROR") from None

    def close(self):
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()
        self.io.shutdown()
        self.process.stdin.close()
        self.process.stdout.close()
