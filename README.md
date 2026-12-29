# ClarifySQL

A Text-to-SQL system that detects ambiguity in questions, asks clarifying
questions, and validates queries before running them.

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
