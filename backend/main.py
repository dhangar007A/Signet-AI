from contextlib import asynccontextmanager
import json
import os
from secrets import compare_digest
from backend.core.checkpoint import Checkpoint, create_checkpoint, compare_checkpoint
from threading import Lock
from typing import Literal
from fastapi import FastAPI, HTTPException, Request, Header
from uuid import uuid4
from backend.core.crypto import digest
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from backend.config import ROOT, DATABASE, ON_VERCEL
from backend.db import Store
from backend.models import Brief
from backend.agents.scout import DEFAULT
from backend.core.orchestrator import seed, pipeline
from backend.core.registry import card, control
from backend.core.audit import log, events, verify_chain
from backend.core.proof import inspect_proof
from backend.attacks.scenarios import run, SCENARIOS, EXTRAS, LabOptions
from backend.attacks.correctness import challenge, Challenge
from backend.core.training import Trainee, train
from backend.attacks.benchmarks import benchmark
from backend.core.assessment import assess, Submission


def create_app(path=DATABASE, delay=2):
    operator_token = os.getenv("SIGNET_OPERATOR_TOKEN", "")
    busy = Lock()
    lab_busy = Lock()

    @asynccontextmanager
    async def lifespan(app):
        app.state.store = Store(path)
        seed(app.state.store)
        with app.state.store.transaction():
            count = app.state.store.sql(
                "UPDATE leases SET revoked=1 WHERE revoked=0"
            ).rowcount
            if count:
                log(app.state.store, "Recovered abandoned leases", count=count)
        yield
        app.state.store.db.close()

    app = FastAPI(title="Signet AI · AgentMesh", lifespan=lifespan)
    origins = [
        f"http://{host}:{port}"
        for host in ["localhost", "127.0.0.1"]
        for port in [5173, 8000]
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Idempotency-Key", "Authorization"],
    )
    hosts = ["localhost", "127.0.0.1", "testserver"]
    if ON_VERCEL:
        hosts.append("*.vercel.app")
        for name in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
            if domain := os.getenv(name):
                hosts.append(domain)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)

    @app.middleware("http")
    async def local(request: Request, call_next):
        from fastapi.responses import JSONResponse

        if (
            operator_token
            and request.url.path.startswith("/api/")
            and request.method != "OPTIONS"
        ):
            expected = ("Bearer " + operator_token).encode()
            if not compare_digest(
                request.headers.get("authorization", "").encode(), expected
            ):
                return JSONResponse({"detail": "Operator sign-in required"}, 401)

        origin = request.headers.get("origin")
        scheme = "https" if ON_VERCEL else request.url.scheme
        same_origin = f"{scheme}://{request.headers['host']}"
        if request.method == "POST" and origin and origin != same_origin and origin not in origins:
            return JSONResponse({"detail": "Dashboard origin required"}, 403)
        return await call_next(request)

    @app.get("/api/state")
    def state(after: int = 0, registry: str | None = None):
        s = app.state.store
        with s.lock:
            agents = []
            for r in s.rows():
                history = [
                    v[0]
                    for v in s.sql(
                        "SELECT score FROM history WHERE agent=? ORDER BY id DESC LIMIT 20",
                        (r["id"],),
                    )
                ]
                agents.append(
                    dict(
                        **card(s, r["id"]).model_dump(),
                        trust=r["score"],
                        strikes=r["strikes"],
                        history=history[::-1],
                    )
                )
            issuer = s.named("Orchestrator")
            # A new serverless instance starts a different signed history.
            if registry and registry != issuer:
                after = 0
            return dict(
                agents=agents, events=events(s, after), running=busy.locked(),
                registry=issuer, temporary=ON_VERCEL,
            )

    @app.post("/api/agents/{agent}/{action}")
    def change(agent: str, action: Literal["pause", "resume", "kill", "release"]):
        s = app.state.store
        try:
            with s.transaction():
                return control(s, agent, action)
        except ValueError as exc:
            raise HTTPException(409, str(exc))

    @app.get("/api/brief")
    def default_brief():
        return DEFAULT

    @app.post("/api/tasks")
    def task(
        brief: Brief | None = None,
        idempotency_key: str | None = Header(None, min_length=1, max_length=100),
    ):
        s = app.state.store
        brief = brief or DEFAULT
        task_id = uuid4().hex
        if not busy.acquire(False):
            raise HTTPException(409, "Task already running")
        try:
            if idempotency_key:
                fingerprint = digest([brief.topic, list(brief.passages.items())])
                with s.transaction():
                    row = s.sql(
                        "SELECT fingerprint,document FROM requests LEFT JOIN proofs USING(task) WHERE key=?",
                        (idempotency_key,),
                    ).fetchone()
                    if row:
                        if row["fingerprint"] != fingerprint:
                            raise HTTPException(409, "IDEMPOTENCY_KEY_REUSED")
                        if not row["document"]:
                            raise HTTPException(409, "TASK_INCOMPLETE_USE_NEW_KEY")
                        return json.loads(row["document"])
                    s.sql(
                        "INSERT INTO requests VALUES(?,?,?)",
                        (idempotency_key, fingerprint, task_id),
                    )
            return pipeline(s, brief, delay, task=task_id)
        except ValueError as exc:
            with s.transaction():
                s.sql("UPDATE leases SET revoked=1 WHERE revoked=0")
                log(s, "Task stopped", reason=str(exc))
            raise HTTPException(409, str(exc))
        finally:
            busy.release()

    @app.get("/api/tasks/latest")
    def latest():
        s = app.state.store
        with s.lock:
            row = s.sql(
                "SELECT document FROM proofs ORDER BY rowid DESC LIMIT 1"
            ).fetchone()
            return json.loads(row[0]) if row else None

    @app.post("/api/proofs/verify")
    def verify_proof(document: dict):
        s = app.state.store
        with s.lock:
            return inspect_proof(document, s.named("Orchestrator"))

    @app.post("/api/assessment")
    def assessment(submission: Submission, simulate_error: bool = False):
        if not lab_busy.acquire(False):
            raise HTTPException(409, "Simulation already running")
        try:
            result = assess(submission, simulate_error)
            with app.state.store.transaction():
                log(app.state.store, "Assessment run", **result)
            return result
        finally:
            lab_busy.release()

    @app.post("/api/benchmarks")
    def benchmarks():
        if not lab_busy.acquire(False):
            raise HTTPException(409, "Simulation already running")
        try:
            result = benchmark()
            with app.state.store.transaction():
                log(app.state.store, "Benchmark", **result)
            return result
        finally:
            lab_busy.release()

    @app.post("/api/training/{stage}")
    def training(
        stage: Literal["trial", "promote", "quarantine", "rehabilitate"],
        trainee: Trainee | None = None,
    ):
        try:
            result = train(stage, trainee)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        with app.state.store.transaction():
            log(app.state.store, "Training simulation", stage=stage, **result)
        return result

    @app.post("/api/challenge")
    def correctness(case: Challenge):
        result = challenge(case)
        s = app.state.store
        with s.transaction():
            log(s, "Correctness challenge", case=case.model_dump(), result=result)
        return result

    @app.post("/api/attacks/{name}")
    def attack(name: str, options: LabOptions | None = None):
        if name not in SCENARIOS and name not in EXTRAS:
            raise HTTPException(404, "Unknown scenario")
        if not lab_busy.acquire(False):
            raise HTTPException(409, "Simulation already running")
        try:
            report = run(name, options)
        finally:
            lab_busy.release()
        s = app.state.store
        with s.transaction():
            log(s, "Attack lab", **report)
        return report

    @app.get("/api/audit/checkpoint")
    def checkpoint():
        s = app.state.store
        with s.lock:
            try:
                return create_checkpoint(s)
            except ValueError as exc:
                raise HTTPException(409, str(exc))

    @app.post("/api/audit/checkpoint")
    def compare(saved: Checkpoint):
        s = app.state.store
        with s.lock:
            return compare_checkpoint(s, saved)

    @app.get("/api/audit/verify")
    def verify():
        s = app.state.store
        with s.lock:
            return verify_chain(s)

    dist = ROOT / "frontend" / "dist"
    if not ON_VERCEL and dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True))
    return app


app = create_app()
