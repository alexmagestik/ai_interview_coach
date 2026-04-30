from collections import defaultdict
from uuid import uuid4

from app.models import Message, Session


class SessionStore:
    def __init__(self) -> None:
        self._sessions: dict[str, Session] = {}
        self._index_by_mode: dict[str, list[str]] = defaultdict(list)

    def create(self, mode: str) -> Session:
        session_id = str(uuid4())
        session = Session(session_id=session_id, mode=mode)
        self._sessions[session_id] = session
        self._index_by_mode[mode].append(session_id)
        return session

    def get(self, session_id: str) -> Session | None:
        return self._sessions.get(session_id)

    def append_message(self, session_id: str, role: str, content: str) -> None:
        session = self._sessions[session_id]
        session.messages.append(Message(role=role, content=content))

    def trim_history(self, session_id: str, keep_last_n: int) -> None:
        session = self._sessions[session_id]
        if len(session.messages) > keep_last_n:
            session.messages = session.messages[-keep_last_n:]


session_store = SessionStore()
