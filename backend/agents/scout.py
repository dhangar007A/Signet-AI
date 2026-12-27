from backend.models import Brief, Facts

DEFAULT = Brief(
    topic="Distributed systems",
    passages={
        "DS-01": "Replication | Maintaining copies of data on multiple nodes",
        "DS-02": "Quorum | The minimum number of participants needed for a decision",
        "DS-03": "Idempotence | Repeating an operation has the same effect as executing it once",
        "DS-04": "Partition | A communication failure separating groups of nodes",
        "DS-05": "Consensus | A protocol for reaching agreement on a shared value",
        "DS-06": "Sharding | Splitting a dataset across nodes by key range or hash",
    },
)


class ScoutAgent:
    @staticmethod
    def run(brief):
        facts = []
        for ref, line in brief.passages.items():
            concept, _, definition = line.partition("|")
            if not ref.strip() or not concept.strip() or not definition.strip():
                raise ValueError("Expected quote ID and Concept | Definition")
            facts.append(
                dict(
                    concept=concept.strip(),
                    definition=definition.strip(),
                    source_quote_id=ref,
                )
            )
        for field in ("concept", "definition"):
            if len({f[field].casefold() for f in facts}) != len(facts):
                raise ValueError("Duplicate " + field)
        return Facts(topic=brief.topic, facts=facts).model_dump()
