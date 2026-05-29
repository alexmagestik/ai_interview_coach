from fastapi import APIRouter, HTTPException

from app.database import session_store
from app.services.database_logger import database_logger
from app.schemas import SessionCreateRequest, SessionHistoryResponse, SessionResponse

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.post("", response_model=SessionResponse)
def create_session(payload: SessionCreateRequest) -> SessionResponse:
    session = session_store.create(mode=payload.mode)
    database_logger.log(
        "session_created",
        session_id=session.session_id,
        mode=session.mode,
    )
    return SessionResponse(session_id=session.session_id, mode=session.mode)


@router.get("/{session_id}", response_model=SessionHistoryResponse)
def get_session(session_id: str) -> SessionHistoryResponse:
    session = session_store.get(session_id)
    if not session:
        database_logger.log("session_not_found", session_id=session_id, details={"endpoint": "get_session"})
        raise HTTPException(status_code=404, detail="Session not found")

    messages = [{"role": m.role, "content": m.content, "timestamp": m.timestamp.isoformat()} for m in session.messages]
    database_logger.log(
        "session_viewed",
        session_id=session.session_id,
        mode=session.mode,
        details={"message_count": len(messages)},
    )
    return SessionHistoryResponse(session_id=session.session_id, mode=session.mode, messages=messages)
