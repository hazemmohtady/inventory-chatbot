from threading import Lock
from typing import Dict, List

from models import SessionMessage


class SessionStore:
    def __init__(self, max_history: int = 20) -> None:
        self._data: Dict[str, List[SessionMessage]] = {}
        self._lock = Lock()
        self._max_history = max_history

    def get(self, session_id: str) -> List[SessionMessage]:
        with self._lock:
            return list(self._data.get(session_id, []))

    def append(self, session_id: str, role: str, content: str) -> None:
        with self._lock:
            history = self._data.setdefault(session_id, [])
            history.append(SessionMessage(role=role, content=content))
            if len(history) > self._max_history:
                self._data[session_id] = history[-self._max_history :]

    def clear(self, session_id: str) -> None:
        with self._lock:
            self._data.pop(session_id, None)
