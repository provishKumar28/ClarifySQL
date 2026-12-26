from app.engine.ambiguity import detect_ambiguity
from app.engine.clarifier import merge_clarification
from app.engine.generator import generate_sql
from app.models.schemas import EngineResponse


def answer_question(
    question: str,
    clarifying_question: str = "",
    answer: str = "",
) -> EngineResponse:
    """Step 1: call with just the question.
    Step 2 (only if clarification was needed): call again with the
    clarifying_question that was shown and the user's answer."""
    if answer:
        final_q = merge_clarification(question, clarifying_question, answer)
        return EngineResponse(
            status="ready", clarified_question=final_q, sql=generate_sql(final_q)
        )

    result = detect_ambiguity(question)

    if not result.answerable:
        return EngineResponse(status="unanswerable", question=result.reason)

    if result.ambiguous:
        return EngineResponse(
            status="needs_clarification",
            question=result.question,
            options=result.options,
        )
    return EngineResponse(
        status="ready", clarified_question=question, sql=generate_sql(question)
    )


if __name__ == "__main__":
    q = input("Question: ").strip()
    resp = answer_question(q)

    if resp.status == "unanswerable":
        print(f"\nCannot answer from this database: {resp.question}")
        raise SystemExit

    if resp.status == "needs_clarification":
        print(f"\n{resp.question}")
        for i, opt in enumerate(resp.options, 1):
            print(f"  {i}. {opt}")
        pick = input("Choose a number or type your own answer: ").strip()
        ans = resp.options[int(pick) - 1] if pick.isdigit() else pick
        resp = answer_question(q, resp.question, ans)

    print(f"\nFinal question: {resp.clarified_question}")
    print(f"SQL:\n{resp.sql}")