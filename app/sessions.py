"""
One conversation per phone call / browser session.
In-memory only: fine for one server process. If you later run several
workers, move this to Redis or the database.
"""

import threading
import time
import uuid
from dataclasses import dataclass, field

from app.ai.agent import make_conversation

SESSION_TTL_SECONDS = 30 * 60


@dataclass
class Session:
    manager: object
    last_used: float = field(default_factory=time.time)
    lock: threading.Lock = field(default_factory=threading.Lock)


_sessions: dict[str, Session] = {}
_registry_lock = threading.Lock()


def _cleanup_locked():
    now = time.time()
    expired = [
        call_id for call_id, s in _sessions.items()
        if now - s.last_used > SESSION_TTL_SECONDS
    ]
    for call_id in expired:
        del _sessions[call_id]


def create_session(call_id: str | None = None) -> tuple[str, Session]:
    """Create a session. Pass the telephone call id later; otherwise a uuid."""
    call_id = call_id or uuid.uuid4().hex

    with _registry_lock:
        _cleanup_locked()
        session = Session(manager=make_conversation())
        _sessions[call_id] = session

    return call_id, session


def get_session(call_id: str) -> Session | None:
    with _registry_lock:
        session = _sessions.get(call_id)
        if session:
            session.last_used = time.time()
        return session


def end_session(call_id: str) -> None:
    with _registry_lock:
        _sessions.pop(call_id, None)