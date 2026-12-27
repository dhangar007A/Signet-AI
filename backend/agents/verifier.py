from pydantic import ValidationError
from backend.models import Quiz
from backend.core.crypto import digest


def check_question(q, facts):
    """Resolve the question text against the corpus before looking at its citation."""
    if q.bloom == "Remember":
        cue = q.prompt.removeprefix("Which concept means “").removesuffix("”?")
        field, answer = "definition", "concept"
        valid = q.prompt == f"Which concept means “{cue}”?"
    else:
        cue = q.prompt.removeprefix("Which description best fits ").removesuffix("?")
        field, answer = "concept", "definition"
        valid = q.prompt == f"Which description best fits {cue}?"
    matches = [f for f in facts.values() if f[field] == cue]
    if not valid or len(matches) != 1:
        return ["UNKNOWN_PROMPT"]
    source = matches[0]
    errors = []
    if q.source_quote_id != source["source_quote_id"]:
        errors.append("CITATION_MISMATCH")
    if q.options[q.answer] != source[answer]:
        errors.append("WRONG_ANSWER")
    if len(set(q.options)) != 4 or not set(q.options) <= {
        f[answer] for f in facts.values()
    }:
        errors.append("INVALID_OPTIONS")
    citation = f"According to [{source['source_quote_id']}], "
    claim = f"{source['concept']} is defined as {source['definition']}."
    if q.explanation != citation + claim:
        errors.append("UNSUPPORTED_EXPLANATION")
    return errors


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
                errors.extend(check_question(q, facts))
        return dict(
            passed=not errors,
            errors=sorted(set(errors)),
            packet_hash=digest(packet),
            quiz_hash=digest(artifact),
        )
