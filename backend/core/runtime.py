"""Deadline-bound parent end of a private pipe. No worker receives a database handle."""

import base64
import json
import subprocess
import sys
import os
from concurrent.futures import ThreadPoolExecutor, TimeoutError

from backend.config import ROOT, ON_VERCEL
from backend.models import SignedEnvelope


def child_env(role=""):
    allowed = {
        "PATH",
        "SYSTEMROOT",
        "WINDIR",
        "TEMP",
        "TMP",
        "USERPROFILE",
        "HOME",
        "APPDATA",
        "LOCALAPPDATA",
        "LANG",
        "LC_ALL",
        "PYTHONUSERBASE",
    }
    # Vercel can provide installed packages through the function's import path.
    if ON_VERCEL:
        allowed.add("PYTHONPATH")
    if role == "QuizBuilderAgent":
        allowed.update({"LLM_API_KEY", "LLM_PROVIDER"})
    return {
        **{k: v for k, v in os.environ.items() if k.upper() in allowed},
        "SIGNET_CHILD": "1",
        "PYTHONUTF8": "1",
    }


def identity_request(directory, op, **data):
    result = subprocess.run(
        [sys.executable, "-m", "backend.agents.identity"],
        cwd=ROOT,
        input=json.dumps(dict(directory=directory, op=op, **data)),
        text=True,
        encoding="utf8",
        capture_output=True,
        timeout=12,
        env=child_env(),
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if result.returncode:
        raise ValueError("WORKER_KEY_UNAVAILABLE")
    return result.stdout.strip()


class WorkerFault(Exception):
    pass


class Worker:
    def __init__(self, secret, role, fault=None, citations=1):
        self.process = subprocess.Popen(
            [sys.executable, "-m", "backend.agents.worker"],
            cwd=ROOT,
            env=child_env(role),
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
                key=(
                    base64.b64encode(secret).decode()
                    if isinstance(secret, bytes)
                    else secret
                ),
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
