from pydantic import ValidationError
from backend.models import Quiz
from backend.core.crypto import digest
from .quiz_builder import prompt


class AuditVerifierAgent:
    @staticmethod
    def run(packet, artifact):
        facts = {f["source_quote_id"]: f for f in packet["facts"]}
        errors = []
        try:
            quiz = Quiz.model_validate(artifact)
        except ValidationError:
            errors.append("INVALID_SCHEMA")
            quiz = None
        raw = artifact if isinstance(artifact, dict) else {}
        questions = raw.get("questions")
        if not isinstance(questions, list) or len(questions) != 5:
            errors.append("QUESTION_COUNT")
        if raw.get("checksum") != digest(packet):
            errors.append("CHECKSUM_MISMATCH")
        seen = set()
        for q in questions if isinstance(questions, list) else []:
            if not isinstance(q, dict):
                continue
            ref = q.get("source_quote_id")
            if not isinstance(ref, str) or ref not in facts:
                errors.append("FABRICATED_CITATION")
            label = " ".join(str(q.get("prompt")).casefold().split())
            if label in seen:
                errors.append("DUPLICATE_QUESTION")
            seen.add(label)
        if quiz and not errors:
            for q in quiz.questions:
                f = facts[q.source_quote_id]
                field = "concept" if q.bloom == "Remember" else "definition"
                if (
                    q.prompt != prompt(f, q.bloom)
                    or q.options[q.answer] != f[field]
                    or len(set(q.options)) != 4
                    or not set(q.options) <= {x[field] for x in facts.values()}
                    or q.explanation
                    != f"According to [{q.source_quote_id}], {f['concept']} is defined as {f['definition']}."
                ):
                    errors.append("INCONSISTENT_FACT")
        return dict(
            passed=not errors,
            errors=sorted(set(errors)),
            packet_hash=digest(packet),
            quiz_hash=digest(artifact),
        )
