from pydantic import BaseModel, Field


class AmbiguityResult(BaseModel):
    ambiguous: bool
    answerable: bool = True
    reason: str = ""
    question: str = ""  # follow-up question to ask the user
    options: list[str] = Field(default_factory=list)  # 2-4 choices


class EngineResponse(BaseModel):
    status: str  # "needs_clarification", "ready", "unanswerable" or "error"
    question: str = ""
    options: list[str] = Field(default_factory=list)
    clarified_question: str = ""
    sql: str = ""
    columns: list[str] = Field(default_factory=list)
    rows: list[list] = Field(default_factory=list)
    error: str = ""