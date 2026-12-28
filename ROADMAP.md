# Signet AI · Top-three submission plan

**Demo hypothesis.** A teacher can see how three agents choose partners, watch a malicious worker lose authority and independently check the resulting worksheet. A judge should be able to change the inputs and reproduce the evidence without a model account.

| Phase | Deliverable | Acceptance check | Rubric |
|---|---|---|---|
| 1 | Live network | Select a node to inspect identity and trust. See active leases, completed work and disconnected Sybil clusters. | Teamwork / discovery 25 |
| 2 | Independent agents and signed proposals | Workers submit signed, task-bound proposals before selection. Derive confidence from measured outcomes. Enforce deadlines, restart safety and one settlement per attempt. | Code quality 20 |
| 3 | Counterfactual comparison | Run the same local inputs through a deliberately naive policy and the full defense. Never weaken the live registry. | Originality 15 |
| 4 | Interactive lab | Vary puppets, fake reviews, replays, corrupted citations and worker faults. Show counts, rejection reasons and recovery times. Exercise scope escalation, changed answers and worker crashes. | Trust / safety 25 |
| 5 | Explainable trust | Show the timeline, asymmetric local penalty, normalized weights, restart mass and incoming contributions. | Trust / safety 25 |
| 6 | Judge Mode | One click runs registration, discovery, teamwork, three attacks, proof and audit checks. Export the measured report and evidence. | Demo / explanation 15 |
| 7 | Release | Keep the original 40 tests green. Exercise the new behavior in Python and the production React bundle. Refresh recorded evidence, documentation and archive. | All categories |

## Engineering constraints

- Keep SQLite, the weighted discovery formula, the three required attacks, signed receipts and the portable proof compatible.
- Use local synthetic data and default deterministic computation. No public posting, spending, external model dependency, blockchain or cluster setup.
- Measure outcomes. Wall-clock timings, identities and signatures naturally differ across runs. Keep performance claims separate from security claims.
- Prefer a working fallback over an elaborate dependency. Treat this as a local prototype and state the trust boundary in the demo.
- Release to main only after tests. Do not publish runtime databases, private keys or credentials.

## Presentation

“Trust is earned. Identity is proven. Every action is accountable.”

Start with a question about the quiz. Show who made it and why they won. Challenge it with a bad submission, let the network recover, then change an answer after delivery. Finish by checking the public evidence without the registry.

## Implementation record

The automated walkthrough verifies the exported report’s embedded packet. Headless Chrome checks covered desktop and phone layouts, a custom study brief, the signed quiz, worker selection, simulated onboarding and failover replay. See the [dashboard captures](docs/screenshots/).

| Inspect | Location |
|---|---|
| Live graph and trust breakdown | Overview → select a node, then open its card in Agents |
| Worker identities and job commitments | Why these workers? → signed proposals in Execution trace |
| Counterfactuals and six exercises | Attack lab → change inputs and run a scenario |
| Guided presentation | Judge Mode → Start walkthrough → Save report |
| Reliability and scoring tests | [Runtime](tests/test_runtime.py) and [playground](tests/test_playground.py) |

## Phases 8–14

| Phase | Acceptance check | Evidence |
|---|---|---|
| 8 · Independent verification | A signed wrong answer passes identity verification and fails content checks | [Challenge tests](tests/test_correctness.py) |
| 9 · Presentation | Inspect signed proposals, zoom the graph and present Judge Mode full screen | [Console](frontend/src/components/Console.tsx) |
| 10 · Onboarding | Two sponsors unlock work. A failure removes access. Retraining retains the strike. | [Training tests](tests/test_training.py) |
| 11 · Measurement | Compare four ring sizes and count false rejections and acceptances | [Benchmark tests](tests/test_benchmarks.py) |
| 12 · Replay | Move between the first lease, failover and final state without mutation | [Replay](frontend/src/components/Replay.tsx) |
| 13 · Assessment | Reject a wrong mark even when the total adds up, then verify the replacement | [Assessment tests](tests/test_assessment.py) |
| 14 · Deployment | Check operator access, file-backed worker identities and signed audit heads | [Hardening tests](tests/test_hardening.py) and [container CI](.github/workflows/checks.yml) |

The benchmark uses synthetic fixtures. Timings vary by machine. Workers share a trusted host. Keep a saved checkpoint outside the registry to detect rollback.
