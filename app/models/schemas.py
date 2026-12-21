from pydantic import BaseModel, Field


class AmbiguityResult(BaseModel):
    ambiguous: bool
    reason: str = ""
    question: str = ""  # follow-up question to ask the user
    options: list[str] = Field(default_factory=list)  # 2-4 choices
