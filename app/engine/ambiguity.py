import json
import re

from app.db.schema_reader import schema_to_text
from app.engine.llm import ask_llm
from app.models.schemas import AmbiguityResult

SYSTEM_PROMPT = """You check whether a user's question about a database is
clear enough to write ONE correct SQL query.

A question is AMBIGUOUS only if reasonable readers would get DIFFERENT
results, for example:
- a metric with several possible definitions (revenue, sales, top, best)
- a column name that exists in several tables (status, created_at)
- a missing time range or date column choice when it changes the answer
- a money total over a table that has a status column (like payments.status
  or orders.status), where including or excluding some statuses changes the
  total. Ask which statuses should count (e.g. only paid, or all).
- a vague word with no defined threshold or meaning (active, low, recent,
  repeat, delayed)

Every option MUST use only tables, columns and values that exist in the
SCHEMA. Never invent a column or a status value. If the question depends
on information the schema does not contain at all (for example delivery
dates or delay), set "answerable" to false, explain in "reason", and use
"" and [] for question and options.

A vague word is NOT unanswerable if it can be defined using existing
columns (for example "active" can be defined from orders, "low" from
stock). Use answerable=false only when the needed data does not exist
in any table.

Do NOT flag questions that are clear, even if they are simple, and do NOT
flag questions that already state the table, metric and filters they want.

When you flag a question, make EACH option a COMPLETE definition: the source
table, the column, and which statuses count.
Example option: "Sum of payments.amount where status = 'paid'".
Give 2 to 4 options.

Reply with ONLY a JSON object, no markdown:
{{"ambiguous": true/false,
  "answerable": true/false,
  "reason": "short reason",
  "question": "one short clarifying question for the user",
  "options": ["option 1", "option 2", "option 3"]}}
If not ambiguous, use "" and [] for the other fields.
If answerable is false, set ambiguous to false.

SCHEMA:
{schema}
"""


def _extract_json(raw: str) -> dict:
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        raise ValueError(f"No JSON in model reply: {raw[:200]}")
    return json.loads(match.group(0))


def detect_ambiguity(question: str) -> AmbiguityResult:
    system = SYSTEM_PROMPT.format(schema=schema_to_text())
    raw = ask_llm(system, question)
    return AmbiguityResult(**_extract_json(raw))


if __name__ == "__main__":
    import sys

    q = " ".join(sys.argv[1:]) or "What is our revenue?"
    print(detect_ambiguity(q).model_dump_json(indent=2))