from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=2)
    mode: str = Field(..., description="vacancy_analysis|questions|answer_practice|self_presentation")
    message: str = Field(..., min_length=1)
    profession: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    mode: str
    answer: str
    retrieved_context: list[str]


class SessionCreateRequest(BaseModel):
    mode: str


class SessionResponse(BaseModel):
    session_id: str
    mode: str


class SessionHistoryResponse(BaseModel):
    session_id: str
    mode: str
    messages: list[dict]
