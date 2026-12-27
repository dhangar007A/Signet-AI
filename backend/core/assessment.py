from backend.agents.grading import GRADE_STEPS, Submission
from backend.db import Store
from .audit import events, verify_chain
from .orchestrator import pipeline, seed
from .proof import inspect_proof


def assess(submission: Submission, simulate_error=False):
    s = Store(":memory:")
    try:
        seed(s, steps=GRADE_STEPS)
        faults = {s.named("RubricEvaluator"): "misgrade"} if simulate_error else {}
        packet = pipeline(s, submission, faults=faults)
        issuer = s.named("Orchestrator")
        return dict(
            name="assessment",
            packet=packet,
            issuer=issuer,
            proof=inspect_proof(packet, issuer),
            trace=events(s),
            integrity=verify_chain(s),
        )
    finally:
        s.db.close()
