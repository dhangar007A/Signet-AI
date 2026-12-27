"""A passive, deliberately weak evaluator. It has no write access to a registry."""

from pydantic import Field
from typing import Literal
from backend.models import Record


class LabOptions(Record):
    puppets: int = Field(default=5, ge=3, le=10)
    spam: int = Field(default=5, ge=1, le=30)
    replays: int = Field(default=1, ge=1, le=20)
    citations: int = Field(default=1, ge=1, le=5)
    fault: Literal["crash", "timeout"] = "crash"
    every: int = Field(default=1, ge=1, le=3)


def compare(samples, naive_rule, rejected, metric, policy):
    """Count acceptances on identical inputs. Reject unexpected inconclusive runs."""
    total = len(samples)
    if not total or not 0 <= rejected <= total:
        raise ValueError("INVALID_COMPARISON")
    return dict(
        metric=metric,
        policy=policy,
        total=total,
        baseline=sum(bool(naive_rule(x)) for x in samples),
        defended=total - rejected,
        rejection_rate=rejected / total,
    )
