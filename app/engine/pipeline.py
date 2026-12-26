from app.db.executor import run_query
from app.engine.ambiguity import detect_ambiguity
from app.engine.clarifier import merge_clarification
from app.engine.generator import generate_sql
from app.engine.validator import SQLValidationError, validate_sql
from app.models.schemas import EngineResponse


def _build_result(clarified_question: str) -> EngineResponse:
    sql = generate_sql(clarified_question)
    try:
        validate_sql(sql)
    except SQLValidationError as e:
        return EngineResponse(status="error", clarified_question=clarified_question,
                              sql=sql, error=f"Blocked by validator: {e}")
    try:
        columns, rows = run_query(sql)
    except Exception as e:
        return EngineResponse(status="error", clarified_question=clarified_question,
                              sql=sql, error=f"Database error: {e}")
    return EngineResponse(status="ready", clarified_question=clarified_question,
                          sql=sql, columns=columns, rows=rows)


def answer_question(
    question: str,
    clarifying_question: str = "",
    answer: str = "",
) -> EngineResponse:
    if answer:
        return _build_result(merge_clarification(question, clarifying_question, answer))

    result = detect_ambiguity(question)
    if not result.answerable:
        return EngineResponse(status="unanswerable", question=result.reason)
    if result.ambiguous:
        return EngineResponse(status="needs_clarification",
                              question=result.question, options=result.options)
    return _build_result(question)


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
    if resp.status == "error":
        print(f"\nERROR: {resp.error}")
    else:
        print(f"\n{' | '.join(resp.columns)}")
        for r in resp.rows[:10]:
            print(" | ".join(str(v) for v in r))
        print(f"({len(resp.rows)} rows)")