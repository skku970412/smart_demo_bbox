from __future__ import annotations

import uuid
from datetime import datetime
from typing import Dict, Optional

from ..schemas.session import SessionCreate, SessionInfo, SessionStatus
from .video_service import video_service


class SessionService:
    """In-memory session registry for inference jobs."""

    def __init__(self) -> None:
        self._sessions: Dict[str, SessionInfo] = {}

    def create_session(self, payload: SessionCreate) -> SessionInfo:
        video = video_service.get_video(payload.video_id)
        if not video:
            raise ValueError(f"video '{payload.video_id}' not found")

        session_id = f"sess_{uuid.uuid4().hex[:8]}"
        session = SessionInfo(
            session_id=session_id,
            video_id=payload.video_id,
            status="starting",
            model_name=payload.model_name,
            created_at=datetime.utcnow(),
            current_frame=0,
            confidence_threshold=payload.confidence_threshold,
        )
        self._sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> Optional[SessionInfo]:
        return self._sessions.get(session_id)

    def finish_session(self, session_id: str) -> Optional[SessionInfo]:
        session = self._sessions.get(session_id)
        if session:
            session.status = "finished"
        return session

    def remove_session(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    def mark_running(self, session_id: str) -> None:
        session = self._sessions.get(session_id)
        if session:
            session.status = "running"


session_service = SessionService()
