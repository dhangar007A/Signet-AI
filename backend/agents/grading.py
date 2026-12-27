"""Synthetic integer exercises. No student identifiers or real-world decisions."""

from pydantic import Field
from typing import Literal, Annotated
from backend.models import Record
from backend.core.crypto import digest

Answer = Annotated[int, Field(ge=-9999, le=9999)]
Weight = Annotated[int, Field(ge=1, le=10)]


class Submission(Record):
    topic: Literal["Arithmetic practice"] = "Arithmetic practice"
    answers: list[Answer | None] = Field(min_length=4, max_length=4)
    weights: list[Weight] = Field(min_length=4, max_length=4)


class Analysis(Record):
    responses: list[dict]
    missing: list[int]


class Grade(Record):
    marks: list[int]
    earned: int
    possible: int


class GradeInput(Record):
    analysis: Analysis
    grade: Grade


class GradeAudit(Record):
    passed: bool
    errors: list[str]
    analysis_hash: str
    grade_hash: str


class SubmissionAnalyzer:
    @staticmethod
    def run(data):
        submission = Submission.model_validate(data)
        return dict(
            responses=[
                dict(item=i + 1, answer=a, weight=w)
                for i, (a, w) in enumerate(zip(submission.answers, submission.weights))
            ],
            missing=[i + 1 for i, a in enumerate(submission.answers) if a is None],
        )


class RubricEvaluator:
    @staticmethod
    def run(analysis):
        rows = analysis["responses"]
        marks = [
            row["weight"] if row["answer"] == solution else 0
            for row, solution in zip(rows, [42, 15, 9, 64])
        ]
        return dict(
            marks=marks, earned=sum(marks), possible=sum(r["weight"] for r in rows)
        )


class GradingAuditor:
    @staticmethod
    def run(analysis, grade):
        # Recompute from the actual exercises, independent of the evaluator's key.
        expected = [6 * 7, 45 // 3, 26 - 17, 2**6]
        rows = analysis["responses"]
        errors = []
        if len(rows) != 4 or len(grade["marks"]) != 4:
            errors.append("WRONG_ITEM_COUNT")
        for item, (row, mark, answer) in enumerate(
            zip(rows, grade["marks"], expected), 1
        ):
            if mark != (row["weight"] if row["answer"] == answer else 0):
                errors.append(f"UNSUPPORTED_MARK_{item}")
        if grade["earned"] != sum(grade["marks"]) or grade["possible"] != sum(
            row["weight"] for row in rows
        ):
            errors.append("TOTAL_MISMATCH")
        return dict(
            passed=not errors,
            errors=errors,
            analysis_hash=digest(analysis),
            grade_hash=digest(grade),
        )


GRADE_STEPS = [
    (
        "SubmissionAnalyzer",
        "submission_analysis",
        "read:synthetic_answers",
        Submission,
        Analysis,
        "Index responses and missing answers",
    ),
    (
        "RubricEvaluator",
        "rubric_scoring",
        "write:practice_marks",
        Analysis,
        Grade,
        "Apply the supplied points per exercise",
    ),
    (
        "GradingAuditor",
        "score_verification",
        "verify:practice_marks",
        GradeInput,
        GradeAudit,
        "Recompute solutions and check marks",
    ),
]


def grade_errors(index, inputs, artifact):
    if index == 0:
        answers, weights = inputs[0]["answers"], inputs[0]["weights"]
        rows = artifact["responses"]
        ok = (
            len(rows) == 4
            and [r["answer"] for r in rows] == answers
            and [r["item"] for r in rows] == [1, 2, 3, 4]
            and [r["weight"] for r in rows] == weights
            and artifact["missing"]
            == [i + 1 for i, a in enumerate(answers) if a is None]
        )
        return [] if ok else ["INVALID_ANALYSIS"]
    if index == 1:
        return GradingAuditor.run(inputs[0], artifact)["errors"]
    verdict = GradingAuditor.run(*inputs)
    return [] if verdict["passed"] and artifact == verdict else ["INVALID_AUDIT"]
