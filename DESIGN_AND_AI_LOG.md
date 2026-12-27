# AgentMesh · Problem 2

**Question.** Can a teacher trace every answer in a generated quiz to a known source, even if a contractor lies about finishing?

**Design.** One local coordinator ranks three specialist roles. It weights skill and permission fit at 45%, seeded EigenTrust at 40% and smoothed completion at 15%. Scout extracts exact source pairs. QuizBuilder creates five multiple-choice questions. AuditVerifier checks schema, evidence, answer semantics, duplicates and the SHA-256 fact digest. Both parties sign a receipt. Only the requester can use it once, and the verified outcome fixes its rating.

**Bonus.** Temporary access badges inspired the leases. An Ed25519 signature identifies the worker. A separate 120-second grant limits what it can do for this specific job. Pause cancels outstanding grants. Resume cannot restore an old grant. A second check before committing the artifact closes the gap between starting work and submitting it.

| Test | Observed response | Reputation |
|---|---|---|
| Forged bid, forged submission, replay | Two invalid signatures, then nonce rejection. The harness identifies the spoofer. | Scout stayed at 0.250000. Shadow stayed at zero and was quarantined. |
| Five invented endorsements, ten reciprocal receipts | Five blocked, four discounted by owner, six disconnected from every seed. | Shady stayed at zero and was quarantined. |
| Malformed quiz claiming completion | Citation and schema checks failed. The requester edge fell from two to zero. QuizBuilder won the retry and the final audit passed. | Lazy started at 0.214286, fell from 0.166667 to 0.071429 on rejection, finished quarantined at 0.087156. |

**Limits.** This is a single-process simulation with generated keys held locally. A compromised host could rewrite history. Real deployments need external checkpoints, independent key custody, authenticated operators and verified owners. Fixed trust thresholds suit this tiny graph. We left out remote execution and free-form grading to keep outcomes reproducible.

**AI log.** Codex (OpenAI) generated the implementation, tests and demo from the supplied architecture and brief. Its first sabotage fixture left the quarantined worker at 0.174312 after the backup earned reviews, obscuring the threshold crossing. The revised fixture distributes earlier verifier work across two workers and reports the immediate drop separately. A redundant second Scout run was replaced with a direct comparison to the source passages. Browser access failed, so the compiled UI was exercised through jsdom against the local API.
