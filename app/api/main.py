from fastapi import FastAPI, HTTPException

from app.api.schemas import AskRequest, ClarifyRequest
from app.db.schema_reader import read_schema
from app.engine.pipeline import answer_question
from app.models.schemas import EngineResponse

app = FastAPI(title="ClarifySQL", version="0.1.0")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/schema")
def schema():
    return read_schema()


@app.post("/ask", response_model=EngineResponse)
def ask(req: AskRequest):
    """Send a question. Returns rows, or a clarification to answer."""
    try:
        return answer_question(req.question)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Engine error: {e}")


@app.post("/clarify", response_model=EngineResponse)
def clarify(req: ClarifyRequest):
    """Send the user's answer to a clarification. Returns the final result."""
    try:
        return answer_question(req.question, req.clarifying_question, req.answer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Engine error: {e}")