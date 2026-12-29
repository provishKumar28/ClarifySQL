# ClarifySQL

A Text-to-SQL system that detects ambiguity in questions, asks clarifying
questions, and validates queries before running them.

# ClarifySQL

**Text-to-SQL that asks before it guesses.**

ClarifySQL turns English questions into MySQL queries. When a question is vague, it asks a clarifying question first instead of silently picking one interpretation.

## The problem

Ask a normal Text-to-SQL tool *"What is our revenue?"* and it picks a definition without telling you. On the sample e-commerce database, the same question has very different answers:

| Definition | Result |
|---|---|
| `payments.amount` where status = 'paid' | 134,935,660.71 |
| `payments.amount`, all statuses (incl. pending, refunded, failed) | 184,861,268.72 |

A silent guess can be off by ~37%. ClarifySQL detects this and asks which definition you want.

## Demo

![Clarification](docs/clarify.png)
![Result](docs/result.png)

## How it works

```
Question
   |
   v
Ambiguity detector (LLM + live schema)
   |-- schema cannot answer it --> "Cannot answer from this database"
   |-- vague --> ask user (options) --> merge answer into one clear question
   |-- clear
   v
SQL generator (LLM + schema)
   v
Validator (sqlglot): SELECT only, one statement, real tables/columns
   v
Executor (read-only MySQL user, 5s timeout, 100-row cap)
   v
Results
```

Three outcomes for every question: **ready**, **needs clarification**, or **unanswerable**.

## Safety (defense in depth)

1. **Validator**: parses SQL with sqlglot; blocks INSERT/UPDATE/DELETE/DROP, `INTO OUTFILE`, multiple statements, and unknown tables or columns.
2. **Read-only database user** (`clarify_ro`, SELECT only): even if the validator missed something, MySQL refuses writes.
3. **Limits**: 5-second query timeout, 100-row cap.
4. **Secrets** live only in `.env` (gitignored); the UI never sees DB credentials or API keys.

## Tech stack

Python 3.12, FastAPI, Streamlit, Groq API (`openai/gpt-oss-120b`), MySQL 8, SQLAlchemy, Pydantic, sqlglot, pytest, Git/GitHub.

## Project structure

```
app/
  api/      FastAPI routes (/ask, /clarify, /health, /schema)
  core/     settings (pydantic-settings)
  db/       connection, schema reader, executor
  engine/   llm, ambiguity, clarifier, generator, validator, pipeline
  models/   Pydantic response models
database/   schema.sql, seed.py (Faker)
ui/         Streamlit app
tests/      validator tests
```

## Setup

```powershell
git clone https://github.com/provishKumar28/ClarifySQL.git
cd ClarifySQL
conda create -n clarifysql python=3.12 -y
conda activate clarifysql
pip install -r requirements.txt
```

1. Install MySQL 8 and create the database: `mysql -u root -p -e "source database/schema.sql"`
2. Create a read-only user:
   ```sql
   CREATE USER 'clarify_ro'@'localhost' IDENTIFIED BY 'your_password';
   GRANT SELECT ON ecommerce.* TO 'clarify_ro'@'localhost';
   ```
3. Copy `.env.example` to `.env` and fill in `DB_PASSWORD`, `GROQ_API_KEY`, and `SEED_DB_PASSWORD` (MySQL root, used only by the seed script).
4. Seed fake data: `python database/seed.py`
5. Run the API: `uvicorn app.api.main:app --reload` (docs at http://127.0.0.1:8000/docs)
6. Run the UI (new terminal): `streamlit run ui/app.py`
7. Run tests: `pytest -q`

## API

| Endpoint | Purpose |
|---|---|
| `GET /health` | Liveness check |
| `GET /schema` | Database schema |
| `POST /ask` | Send a question; returns rows, a clarification, or "unanswerable" |
| `POST /clarify` | Send the user's answer to a clarification; returns final rows |

The engine is stateless: the client sends the original question and the clarifying question back with the answer.

## Known limitations

- One clarification round; the merged question is not re-checked for ambiguity.
- LLM output varies between calls, so options can differ for the same question.
- Validator column checks are simple and may misjudge very complex subqueries.
- `/schema` is unauthenticated; add auth before any deployment.
- Single database (MySQL); the connection layer is isolated to ease adding PostgreSQL.

## Changelog

- **Step 0:** Set up Conda env `clarifysql` (Python 3.12), Git, and repo.
- **Step 1:** Created folder structure, installed dependencies (requirements.txt), added MySQL e-commerce schema (8 tables, intentionally ambiguous columns), read-only DB user, and .env.example.
- **Step 2:** Added database/seed.py (Faker) to load 1,000 customers, 200 products, 5,000 orders, 12,585 order items, 4,672 payments and 2,000 reviews. Re-runnable.
- **Step 3:** Added app/core/config.py (pydantic-settings), app/db/connection.py (read-only SQLAlchemy engine) and app/db/schema_reader.py (tables, columns, foreign keys as LLM-ready text).
- **Step 4:** Added app/engine/llm.py (Groq wrapper, openai/gpt-oss-120b) and app/engine/generator.py (question + schema -> SQL).
- **Step 5:** Added app/models/schemas.py (Pydantic AmbiguityResult) and app/engine/ambiguity.py (detects vague questions before SQL generation).
- **Step 6:** Added app/engine/clarifier.py (merges user's answer into the question) and app/engine/pipeline.py (answer_question: detect ambiguity -> clarify -> generate SQL).
- **Step 6b:** Improved ambiguity prompt so options are complete definitions including status filters.
- **Step 6c:** Added 'answerable' check so the system refuses questions the schema cannot answer instead of inventing options.
- **Step 7:** Added validator (sqlglot: SELECT-only, single statement, real tables/columns), executor (5s timeout, 100-row cap) and tests; pipeline now returns real rows.
- **Step 8:** Added FastAPI backend (app/api/main.py): GET /health, GET /schema, POST /ask, POST /clarify with Pydantic request validation. Run: uvicorn app.api.main:app --reload
- **Step 9:** Added Streamlit UI (ui/app.py) that talks to the FastAPI backend: question box, clarification buttons, SQL and results table. Run: streamlit run ui/app.py
- **Step 10:** Rewrote README (problem, demo, architecture, safety, setup, limitations).
