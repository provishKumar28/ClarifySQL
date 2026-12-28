from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class ClarifyRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    clarifying_question: str = Field(min_length=1, max_length=500)
    answer: str = Field(min_length=1, max_length=500)
