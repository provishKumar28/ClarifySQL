import re

from app.db.schema_reader import schema_to_text
from app.engine.llm import ask_llm

SYSTEM_PROMPT = """You are an expert MySQL 8 analyst.
Convert the user's question into ONE MySQL SELECT query.

Rules:
- Use ONLY the tables and columns in the schema below.
- Output ONLY the SQL, no explanation, no markdown fences.
- SELECT statements only. Never modify data.
- Add LIMIT 100 unless the question asks for an aggregate.

SCHEMA:
{schema}
"""


def clean_sql(raw: str) -> str:
    """Strip markdown fences the model sometimes adds anyway."""
    raw = re.sub(r"^```(?:sql)?", "", raw.strip(), flags=re.IGNORECASE)
    raw = re.sub(r"```$", "", raw.strip())
    return raw.strip().rstrip(";") + ";"


def generate_sql(question: str) -> str:
    system = SYSTEM_PROMPT.format(schema=schema_to_text())
    return clean_sql(ask_llm(system, question))


if __name__ == "__main__":
    import sys

    q = " ".join(sys.argv[1:]) or "How many customers are there?"
    print(generate_sql(q))