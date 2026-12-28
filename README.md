# Signet AI · AgentMesh

**A quiz that carries its own proof.** A teacher supplies a few local passages. Three agents discover partners, produce a five-question quiz and sign their work. Change one answer afterward and the verifier identifies the affected delivery, even on another machine without the original database.

[90-second demo guide](INTERVIEW.md) · [Design, attack results & AI log](DESIGN_AND_AI_LOG.md) · [Recorded offline walkthrough](DEMO.html) · [Roadmap and acceptance checks](ROADMAP.md)

## Run it

Python 3.11+ with pip and Node 22 LTS with npm. Use a virtual environment if available.

```sh
git clone https://github.com/dhangar007A/Signet-AI.git
cd Signet-AI
python run.py
```

Open **[the dashboard](http://127.0.0.1:8000)** or [API docs](http://127.0.0.1:8000/docs). Setup installs packages and builds the frontend. Once installed, `python -m uvicorn backend.main:app` starts the built app offline. No account, API key or remote model required. For a zero-install preview, download the repository and open `DEMO.html` locally. Use the arrow keys to step through four recorded runs.

For Docker, use `docker compose up --build` instead of `python run.py`. The non-root container binds to loopback on port 8000 and keeps the database and keys together in the registry volume.

## Deploy a public demo on Vercel

1. Import the GitHub repository on Vercel. Select `main`, project name `signet-ai`, root `./` and the Services preset.
2. Use the committed [vercel.json](vercel.json). FastAPI handles `/api/*` and Vite serves the dashboard and assets. Browser requests use the same domain. The two services have zero runtime bindings.
3. Leave the environment fields empty for the open demo. Keep Vercel system environment variables enabled so the API sees `VERCEL=1`. Select Deploy.
4. Open `/api/state` on the deployment URL and check for agents. Open the root dashboard, run a task and verify the quiz. Use Attack lab to reproduce a failure.

Anyone with access can run tasks and control agents. Each Vercel function instance keeps its own in-memory SQLite registry. Restarts and instance changes can reset the visible identities, audit history and trust scores. Save proofs while the session is active. Use synthetic inputs.

## Start with Judge Mode

Select **Judge Mode → Start walkthrough**. It checks existing registrations, runs one real task and all three required attacks, verifies a deliberately changed copy and checks the audit chain. **Skip pauses** runs at machine speed. **Save report** exports the eight stages as JSON. The report contains the independently signed packet under `findings[1].evidence.packet`. The report itself is a presentation record. Its checkpoint covers this registry's history up to the check.

## Try to break it

1. **Edit brief → Load graph theory → Use this brief → Run 3-agent task**. Inspect **Why these workers?** for the weighted breakdown. Answer a question and check its source.
2. **Verify original → Change one answer**. The second operation modifies a temporary copy. **Save proof** exports the original JSON.
3. **Attack lab** runs each scenario against an isolated SQLite network. All scenarios use real signatures and the same verification or reputation functions as normal work. Each full simulation trace is committed to the main audit chain.
4. **Pause** during a live stage to cancel the outstanding lease. Resume from Agents. Pause QuizBuilderAgent before another run to see ReviewDeckAgent win on its own. **Kill is permanent** for that local identity. Start a separate registry by setting MESH_DB to a different filename before startup.

| Attack | Measured outcome |
|---|---|
| Impersonation | Two forged messages rejected, then a captured signed bid blocked by its reused nonce. Victim unchanged at 0.200000. |
| Fake reviews | Five unearned reviews blocked. Four self-dealing receipts discounted. Six cross-owner edges stranded without a path from any anchor. ShadyAgent stayed at zero. |
| Bad work | LazySaboteur won discovery, dropped from 0.161616 to 0.080808 on rejection and was quarantined. QuizBuilderAgent won rediscovery. The retry produced a verified quiz. |
| Scope escalation | A real Scout signature could not authorize a write under a read lease. |
| Edited packet | A changed answer with the original “passed” flag failed the receipt hash check. |
| Worker failure | A process exit or missed deadline triggered rediscovery. The backup completed the packet without a fabricated bad-work strike. |

Use the **Attack lab** tab to tune the input sizes. Each comparison states the simpler rule evaluated on the same samples. For example, treating *all* identities as seeds gives ShadyAgent 0.349794 on the default reciprocal graph. Approved seeds alone give it 0.000000. The comparison never changes the live policy. Timings show elapsed milliseconds on the running machine. Recovery spans the failover event through the completed replacement proof.

## Follow-up demos

- In **Attack lab**, choose a signed wrong answer. Inspect the passing signature and the failing content check side by side. Run benchmarks to download counts for four ring sizes and a measured recovery time.
- In **Audit trail**, select a bad-work simulation and jump to failover. Scrubbing the timeline reconstructs the recorded state without rerunning workers. Save a signed checkpoint separately and compare it after another run.
- In **Agents**, trace a trainee from restricted practice through sponsorship, failed work and supervised return. Each milestone runs from scratch in an isolated registry.
- In **Assessment**, inject a scoring error. The auditor recomputes the mark for each answer and a backup corrects the grade. Use `scripts/verify.py` with the assessment coordinator DID pinned separately. Each simulation has its own issuer.

## Architecture

```mermaid
flowchart LR
    H[Teacher] -->|brief| O[Coordinator]
    O --> A[Signed worker proposals]
    A --> D[Rank eligible agents]
    T[Seeded EigenTrust] --> D
    D --> L[Signed lease]
    L --> S[Scout]
    S -->|cited facts| B[Selected builder]
    B -->|five questions| V[Verifier]
    V -->|failed receipt and exclusion| D
    V -->|accepted deliveries| P[Portable proof]
    P -->|public verification| H
    R[Bilateral receipts] --> T
    V --> R
    H -->|pause or revoke| L
```

- [Discovery](backend/core/discovery.py) combines 45% capability and permission fit, 40% seeded trust and 15% smoothed reliability. Every stage performs a fresh selection. Two builders compete for one role. The alternate uses a related skill and works backward through the passages.
- [Workers](backend/agents/worker.py) run as child processes over [private JSON pipes](backend/core/runtime.py). Eligible agents sign proposals bound to the job and input digest. The coordinator independently recomputes reliability from verified outcomes. Worker responses have an eight-second deadline. The timeout fixture shortens this to 250 ms during work.
- [Delegation](backend/core/orchestrator.py) checks the winning worker's [lease](backend/core/leases.py) before compute and again at commit. The worker independently checks scope, identities, expiry and grant signature. No database transaction spans worker computation. The dashboard watches progress through a cursor every 450 ms.
- [Trust](backend/core/trust.py) verifies both receipt signatures, requester, worker, outcome and single use. It clips successes minus three times failures at zero, normalizes rows and falls back to the seed vector for empty rows. Iteration uses 20% restart and L1 tolerance 1e-6.
- [Proof](backend/core/proof.py) binds the supplied brief, the three successful outputs and their receipts. The verifier checks the pinned coordinator DID, worker identities, seven signatures, artifact hashes, exact source extraction and quiz semantics. A failed attempt stays in the audit trail.
- [Audit](backend/core/audit.py) links events by SHA-256 with SQLite triggers against edits and deletions. Save the head independently to detect privileged rewrites or tail truncation.

## Terminal and offline checks

For terminal-only use, install with `python -m pip install -r requirements.txt`. All CLI runs use disposable local registries.

```sh
python scripts/run_attacks.py
python scripts/run_attacks.py --demo
python scripts/run_attacks.py --attack impersonation
python scripts/run_attacks.py --attack fake_reviews
python scripts/run_attacks.py --attack bad_work
python scripts/run_attacks.py --attack scope
python scripts/run_attacks.py --attack tamper
python scripts/run_attacks.py --attack worker_failure
python scripts/run_attacks.py --attack all --json
python scripts/run_attacks.py --export signet-quiz.json
python scripts/verify.py signet-quiz.json --issuer "TRUSTED_COORDINATOR_DID"
python scripts/export_demo.py
python scripts/benchmark.py
python -m pytest -q
```

Replace the placeholder with the DID printed at export or read directly from the trusted Orchestrator card in Agents. Never trust an issuer solely because it appears inside the file being checked. A valid proof exits 0. A failed verification exits 1. For a dashboard proof use the DID from that dashboard, since CLI identities are ephemeral.

For development start the API and run `npm run dev` in frontend. With a fresh production server running, `node frontend/smoke.mjs` exercises the compiled dashboard through jsdom and adds a task and reports to the local registry. The [CI workflow](.github/workflows/checks.yml) uses an in-memory test server.

## HTTP interface

| Method | Route | Behavior |
|---|---|---|
| GET | /api/state?after=0 | Cards, histories and events after the given cursor |
| GET | /api/brief | Example local reference passages |
| POST | /api/tasks | Default or custom brief. Concurrent or interrupted jobs return 409. |
| GET | /api/tasks/latest | Last completed proof or null |
| POST | /api/proofs/verify | Check a proof against this registry’s coordinator |
| POST | /api/agents/{did}/{action} | pause, resume, release from quarantine, kill |
| POST | /api/attacks/{name} | impersonation, fake_reviews, bad_work, scope, tamper, worker_failure |
| GET | /api/audit/verify | Count and head hash or the first invalid row |
| GET, POST | /api/audit/checkpoint | Download a signed head or compare a saved head with the current history |
| POST | /api/challenge | Try `{"case":"signed_wrong","question":1}` |
| POST | /api/training/{stage} | trial, promote, quarantine, rehabilitate |
| POST | /api/benchmarks | Synthetic test results and local timings |
| POST | /api/assessment?simulate_error=true | Try `{"answers":[42,16,null,64],"weights":[2,3,1,4]}` |

Attack POST bodies accept optional JSON fields `puppets` (3–10), `spam` (1–30), `replays` (1–20), `citations` (1–5), `fault` (crash or timeout) and `every` (1–3). The CLI accepts the same object via `--options`. The `all` preset covers the three mandatory attacks.

For retry-safe task submission, use the optional `Idempotency-Key` header. Reusing it with the same ordered input returns the saved proof. A changed brief, concurrent request or incomplete run yields 409. Use a new key after interruption. Startup cancels any abandoned grants.

A custom brief includes a topic and 5–30 passages. IDs, terms and definitions must be unique.

```json
{"topic":"Graphs","passages":{"a":"Vertex | A node of a graph","b":"Edge | A connection between vertices","c":"Loop | An edge from a vertex to itself","d":"Degree | Number of incident edge ends","e":"Triangle | A cycle of length three"}}
```

## Scope and assumptions

Use synthetic inputs, one FastAPI server process and loopback only. Operator access is open by default. To restrict all `/api/` calls, set `SIGNET_OPERATOR_TOKEN` in `.env` before startup. The dashboard prompts on 401 and holds the token in memory. Other clients must send an Authorization header with the Bearer scheme.

On fresh persistent registries, workers generate keys in child processes and store them alongside the database in `<database>.keys/`. The coordinator, legacy workers and disposable registries use SQLite key storage. Protect the database, key directory and .env together. The host is trusted and workers share an OS user. Card signing uses sorted compact UTF-8 JSON with a constrained data model implementing a subset of RFC 8785.

The coordinator and four specialists are operator-approved seeds. New agents have no incoming trust by default. The attack harness injects past signed jobs before the first scoring round. The floor is min(0.15, 0.75 / approved seed count), so extra unapproved identities cannot lower it. Quarantine release preserves strikes and reputation. A revoked agent remains excluded.

Optional local integration uses `LLM_PROVIDER=local` plus `LLM_API_KEY` in .env. Only then does the builder POST facts to http://127.0.0.1:8080/order with a bearer token. It accepts a permutation of zero-based indices in the order field. On failure it restores corpus order. Generation and verification remain deterministic by default.
