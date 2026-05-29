from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.config import settings
from app.database import session_store
from app.services.database_logger import database_logger
from app.schemas import ChatRequest, ChatResponse
from app.services.llm_service import llm_service
from app.services.prompt_builder import build_system_prompt
from app.services.rag_service import rag_service

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _load_base_prompt() -> str:
    prompt_path = Path(__file__).resolve().parent.parent / "prompts" / "system_prompt.txt"
    return prompt_path.read_text(encoding="utf-8")


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    session = session_store.get(payload.session_id)
    if not session:
        database_logger.log(
            "session_not_found",
            session_id=payload.session_id,
            mode=payload.mode,
            details={"endpoint": "chat"},
        )
        raise HTTPException(status_code=404, detail="Session not found")

    rag_query = f"{payload.profession or ''} {payload.mode} {payload.message}".strip()
    rag_context = rag_service.retrieve(rag_query, top_k=settings.rag_top_k)

    system_prompt = build_system_prompt(
        base_prompt=_load_base_prompt(),
        mode=payload.mode,
        rag_context=rag_context,
    )

    history = [{"role": m.role, "content": m.content} for m in session.messages]
    answer = llm_service.generate(
        system_prompt=system_prompt,
        history=history,
        user_message=payload.message,
    )

    session_store.append_message(payload.session_id, "user", payload.message)
    session_store.append_message(payload.session_id, "assistant", answer)
    session_store.trim_history(payload.session_id, settings.history_limit)

    database_logger.log(
        "chat_message",
        session_id=payload.session_id,
        mode=payload.mode,
        details={
            "profession": payload.profession,
            "message_length": len(payload.message),
            "answer_length": len(answer),
            "rag_chunks": len(rag_context),
            "history_messages": len(history),
        },
    )

    return ChatResponse(
        session_id=payload.session_id,
        mode=payload.mode,
        answer=answer,
        retrieved_context=rag_context,
    )
