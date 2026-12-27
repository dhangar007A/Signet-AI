from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Skill(Record):
    tag: str
    input_schema: dict
    output_schema: dict


class AgentCard(Record):
    schema_version: Literal["1.0"] = "1.0"
    agent_id: str
    name: str
    owner_id: str
    description: str
    capabilities: list[Skill]
    allowed_permissions: list[str]
    public_key_b64: str
    status: Literal["active", "paused", "quarantined", "revoked"] = "active"
    is_seed_anchor: bool = False
    signature: str = ""


class SignedEnvelope(Record):
    payload: dict
    agent_id: str
    timestamp: int
    nonce: str = Field(min_length=16)
    signature: str = ""


class Lease(Record):
    lease_id: str
    task_id: str
    subtask_id: str
    grantor_id: str
    grantee_id: str
    allowed_scope: list[str]
    expires_at: int
    revoked: bool = False
    signature: str = ""


class Receipt(Record):
    task_receipt_id: str
    task_id: str
    subtask_id: str
    requester: str
    worker: str
    artifact_hash: str
    verified: bool
    requester_signature: str = ""
    worker_signature: str = ""


class AuditEvent(Record):
    timestamp: int
    kind: str
    data: dict
    prev_hash: str
    event_hash: str


class Brief(Record):
    topic: str = Field(min_length=1, max_length=100)
    passages: dict[
        Annotated[str, Field(min_length=1, max_length=64)],
        Annotated[str, Field(min_length=3, max_length=1000)],
    ] = Field(min_length=5, max_length=30)

    @model_validator(mode="after")
    def validate_sources(self):
        if not self.topic.strip():
            raise ValueError("Supply a topic")
        pairs = [line.partition("|") for line in self.passages.values()]
        if not all(k.strip() for k in self.passages):
            raise ValueError("Each source needs an ID")
        for column in (0, 2):
            values = {row[column].strip().casefold() for row in pairs}
            if "" in values or len(values) != len(pairs):
                raise ValueError("Use unique Concept | Definition pairs")
        return self


class Facts(Record):
    topic: str
    facts: list[dict[str, str]]


class Question(Record):
    prompt: str
    options: list[str] = Field(min_length=4, max_length=4)
    answer: int = Field(ge=0, le=3)
    explanation: str = Field(min_length=25)
    bloom: Literal["Remember", "Understand"]
    source_quote_id: str


class Quiz(Record):
    questions: list[Question] = Field(min_length=5, max_length=5)
    checksum: str


class Bundle(Record):
    packet: Facts
    quiz: Quiz


class Verdict(Record):
    passed: bool
    errors: list[str]
    packet_hash: str
    quiz_hash: str
