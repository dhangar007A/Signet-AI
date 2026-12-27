# Signet AI · AgentMesh | Problem 2

**Can a teacher establish who made a quiz and which delivery changed?** The teacher supplies synthetic passages. Scout extracts concepts with quote IDs. A selected builder creates five cited questions. AuditVerifier checks schema, source text, answers, explanations, duplicates and the packet digest. Everything runs locally.

**Selection and trust.** The coordinator ranks workers by skill and permission fit (45%), seeded EigenTrust (40%) and smoothed completion rate (15%). Two real builders compete. Pausing the primary changes both the winner and which facts appear. Each outcome creates a bilateral Ed25519 receipt. Only the requester may review it, once. A verified failure costs three successes on that edge.

**Two ideas beyond the brief.** Temporary visitor badges inspired the two-minute leases. Pause cancels authority immediately. A second lease check protects the commit even if computation already started. A teacher forwarding a worksheet inspired the portable proof. Three signed receipts plus one coordinator signature let another machine validate all seven signatures, the cited sources and the answer key using a separately trusted coordinator DID.

| Attack | What happened | Reputation |
|---|---|---|
| Impersonation | Both forgeries failed signature checks. Replaying a valid bid reused a nonce. The harness identifies the test signer. | Scout stayed at 0.200000. Shadow stayed at zero and was quarantined. |
| Fake reviews | Five missing receipts blocked. Four self-deals had zero weight. The other six edges had no path from a seed. | Shady stayed at zero and was quarantined. |
| Bad work | Schema, count, checksum and citation checks failed. Two prior requester wins minus three clipped to zero. The backup completed the task. | Lazy started at 0.202020. On rejection it fell from 0.161616 to 0.080808 and was quarantined. |

**Controlled comparison.** On the same reciprocal graph, seeding every account gives ShadyAgent 0.349794. Restricting seeds to approved identities drops it to zero.

**Independent check.** A valid signature can accompany a wrong answer. The verifier checks the supplied passages independently of generation. Synthetic tests accepted 5/5 valid submissions and rejected 25/25 altered or incorrect ones. A second workflow checks weighted marks and retries a faulty grade.

**Limits.** Workers share a trusted OS account. Production needs separate key custody and per-user access controls. Save signed checkpoints externally. Verification establishes fidelity to supplied text. Grading uses synthetic numeric inputs.

**AI log.** OpenAI Codex translated the supplied design and competition brief into code, tests and a recorded walkthrough. Its original coordinator recognized a saboteur by name, and the normal demo had no competing builder. The revised runner binds implementations to registered identities, isolates fault injection in the lab and logs both rankings. An earlier fixture obscured the immediate trust drop, so the report now separates initial, rejection and final scores. The compiled UI was tested with jsdom against FastAPI after browser access failed.
