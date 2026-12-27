import os
from backend.core.crypto import digest


def order(facts):
    # Optional local adapter can choose emphasis, never invent source content.
    key = os.getenv("LLM_API_KEY")
    if os.getenv("LLM_PROVIDER") == "local" and key:
        import httpx

        try:
            response = httpx.post(
                "http://127.0.0.1:8080/order",
                trust_env=False,
                timeout=2,
                headers={"Authorization": "Bearer " + key},
                json={"facts": facts},
            )
            response.raise_for_status()
            indices = response.json()["order"]
            if (
                isinstance(indices, list)
                and all(type(i) == int for i in indices)
                and sorted(indices) == list(range(len(facts)))
            ):
                return [facts[i] for i in indices]
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            pass
    return facts


def prompt(f, bloom):
    if bloom == "Remember":
        return "Which concept means “" + f["definition"] + "”?"
    return "Which description best fits " + f["concept"] + "?"


class QuizBuilderAgent:
    select = staticmethod(order)

    @classmethod
    def run(cls, packet):
        facts = cls.select(packet["facts"])
        questions = []
        for i, f in enumerate(facts[:5]):
            bloom = "Remember" if i % 2 == 0 else "Understand"
            field = "concept" if bloom == "Remember" else "definition"
            answer = (3 * i + 1) % 4
            options = [facts[(i + j - answer) % len(facts)][field] for j in range(4)]
            ref = f["source_quote_id"]
            explanation = (
                f"According to [{ref}], {f['concept']} is defined as {f['definition']}."
            )
            questions.append(
                dict(
                    prompt=prompt(f, bloom),
                    options=options,
                    answer=answer,
                    explanation=explanation,
                    bloom=bloom,
                    source_quote_id=ref,
                )
            )
        return dict(questions=questions, checksum=digest(packet))


class ReviewDeckAgent(QuizBuilderAgent):
    @staticmethod
    def select(facts):
        return list(reversed(facts))
