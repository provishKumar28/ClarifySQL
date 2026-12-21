from app.engine.llm import ask_llm

MERGE_PROMPT = """Rewrite the user's original question so it includes their
clarification, as ONE clear, self-contained question about the database.
Output ONLY the rewritten question, nothing else.

Original question: {question}
Clarifying question asked: {clarifying_question}
User's answer: {answer}
"""


def merge_clarification(question: str, clarifying_question: str, answer: str) -> str:
    prompt = MERGE_PROMPT.format(
        question=question,
        clarifying_question=clarifying_question,
        answer=answer,
    )
    return ask_llm("You rewrite questions precisely.", prompt).strip()