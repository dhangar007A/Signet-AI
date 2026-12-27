# AgentMesh

A teacher supplies local passages. Three signed workers turn them into a study packet and five checkable questions. Try the [offline walkthrough](DEMO.html) or run the live system. See the [design, measured results and AI log](DESIGN_AND_AI_LOG.md).

## Start

Use Python 3.11+ with pip and Node 22 LTS with npm. From this directory, preferably in an activated virtual environment, run

```sh
python run.py
```

Open **http://127.0.0.1:8000**. The first setup installs dependencies from package registries and builds React. No API key or cloud account is required. Once installed, run offline with `python -m uvicorn backend.main:app`. For frontend development run `npm run dev` in frontend alongside the API. Use a single server worker.

## Judge's route

1. Click **Run 3-agent task**. Expand Discovery to compare every candidate. Inspect the signed lease, source packet, submission, bilateral receipt, trust deltas and verified questions. Each live stage waits two seconds to leave time for intervention.
2. Click **Bad work**. Compare the two builder selections and the score at rejection. Then try **Impersonation** and **Fake reviews**. Inspect simulation details for alerts and the complete nested hash chain. Each attack uses a fresh in-memory registry. The main audit log records its full report.
3. Start another task, switch to **Agents**, and pause the current worker. Submission fails. Resume and rerun. The red kill control permanently revokes that identity. Select the agent name for the full signed card. **Audit trail → Verify chain** checks every link.
4. The local database is mesh.db. To start a separate network, set MESH_DB to another filename before startup. Never distribute a database, which contains generated test signing keys.

## CLI and tests

For terminal-only use, install with `python -m pip install -r requirements.txt`. CLI runs use fresh fixtures.

```sh
python scripts/run_attacks.py
python scripts/run_attacks.py --demo
python scripts/run_attacks.py --attack impersonation
python scripts/run_attacks.py --attack fake_reviews
python scripts/run_attacks.py --attack bad_work
python scripts/run_attacks.py --attack all --json
python scripts/export_demo.py
python -m pytest -q
```

The first command runs teamwork. The demo adds all attacks. Append `--json` for full traces. Open DEMO.html locally and use arrow keys for a recorded four-step walkthrough. With the production server running, `node frontend/smoke.mjs` tests compiled React controls against the live local API, adding a task and three reports.

## API

Interactive docs at http://127.0.0.1:8000/docs. Use synthetic inputs only.

| Method and path | Result |
|---|---|
| GET /api/state?after=0 | Signed cards, score histories, running flag and audit entries after a cursor |
| POST /api/tasks | No body for the local corpus, or a brief below. Returns packet, quiz and verdict. Concurrent or interrupted jobs return 409. |
| POST /api/agents/{did}/{action} | pause, resume, release (unquarantine), kill (irreversible) |
| POST /api/attacks/{name} | impersonation, fake_reviews or bad_work |
| GET /api/audit/verify | Count and head digest, or first invalid row |

Each passage uses a unique ID and a unique concept and definition separated by a vertical bar. Supply 5–30 passages.

```json
{"topic":"Graph basics","passages":{"a":"Vertex | A node of a graph","b":"Edge | A connection between vertices","c":"Loop | An edge from a vertex to itself","d":"Degree | Number of incident edge ends","e":"Triangle | A cycle of length three"}}
```

## Engineering notes

- Edit ranking weights and the explicit synonym map in backend/core/discovery.py. Reliability is (verified successes + 1)/(reviewed tasks + 2) excluding self-deals. The three specialists and the coordinator are operator-approved anchors. Other identities begin at zero. The lab grants a newcomer historical receipts before its first scoring round.
- backend/core/trust.py clips successes minus three times failures at zero, normalizes rows and uses seed fallback. Iteration starts at the seed vector with 20% restart and L1 tolerance 1e-6. Trust sums to one. The 0.15 cutoff is for this small fixture. Human release leaves strikes and score intact.
- backend/core/leases.py checks a signed envelope, live status, grant, job, step, exact action scope and expiry. The job releases the SQLite lock during computation. Pause and kill prevent the result committing, without terminating Python threads.
- Card signatures cover sorted compact UTF-8 JSON excluding signature. This subset does not implement all RFC 8785 number rules. Replay nonces persist across restarts. Identity, registration, signing, reviews and settlement stay inside the process. The local operator API has no login. Keep it on loopback.
- The verifier uses deterministic rules at builder submission and repeats the audit under a separate verification lease. The attack harness knows which simulated key forged a message. An arbitrary invalid signature alone cannot identify its sender.
- Optional .env settings LLM_PROVIDER=local and LLM_API_KEY enable a private loopback adapter. POST http://127.0.0.1:8080/order receives a facts array and bearer token and may return an order array containing a permutation of zero-based indices. Errors fall back to corpus order. Only question selection changes. No external model service is contacted.
- The attack fixtures model synthetic completed jobs and prior history via the internal receipt issuer. Their identities cannot affect the main registry. Audit chaining detects changed rows, but cannot prove completeness against a privileged rewrite or tail truncation without an independent saved head.
