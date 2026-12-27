# A 90-second walkthrough

For automatic playback, select **Judge Mode → Start walkthrough**. Finish with **Save report**. Use the manual sequence below to invite live questions or demonstrate interruption.

Start with a decision a teacher can check. “If a quiz arrives with the wrong answer, who produced it, what evidence did they use, and can I prove it changed?”

1. **0–20 s** · Edit brief → Load graph theory → Use this brief → Run 3-agent task. Open **Why these workers?** while it runs. Both builders have permission. The exact skill beats the related skill. Each step gets a separate two-minute lease.
2. **20–35 s** · Answer a question, expand its source, and click **Verify original**. Then **Change one answer**. The verifier identifies the synthesis step from its receipt hash. The real packet stays intact.
3. **35–55 s** · Click **Bad work**. Inspect why LazySaboteur actually won, why it lost its requester edge, and why QuizBuilderAgent won the retry. The coordinator has no knowledge of the attacker’s name.
4. **55–75 s** · Click **Impersonation**, then **Fake reviews**. Call out the untouched victim, the nonce rejection, four discounted edges and zero incoming seed mass. Verify the audit chain.
5. **75–90 s** · Start another task and press the inline pause control during a lease. Show that nothing from the paused worker commits. Resume in Agents. For a second route, pause QuizBuilderAgent *before* starting. The independent ReviewDeckAgent builds from the other end of the corpus. Restore the worker afterward.

## Live engineering changes

| If asked | Start here | Confirm |
|---|---|---|
| How do newcomers compete? | `backend/core/discovery.py` and `backend/core/trust.py` | Reliability starts at 1/2. A completely disconnected newcomer needs an approved bootstrap interaction before competing. |
| Why two checks on a lease? | `backend/core/orchestrator.py` | `python -m pytest -q -k interrupt` holds a worker in flight. |
| Where is the penalty? | `backend/core/trust.py`, inside recalc | Change −3 to −1 and predict the impact before rerunning the sabotage test. Revert after demonstrating. |
| What if someone edits the quiz? | `backend/core/proof.py` | `python -m pytest -q -k 'tamper or offline'` |
| What would you change at scale? | Seed selection, control authentication, key custody and pagination | Normalized mass is finite. Show how the floor changes with approved seeds and discuss the limits of that heuristic. |
| Can a signed answer be wrong? | Attack lab → signed wrong answer | Show the valid signature, then trace the verifier’s independent source check. |

The portable proof checks historical deliveries and the deterministic quiz contract. It cannot establish that the source passages themselves are true or that a signer is still authorized today.
