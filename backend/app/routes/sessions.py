from fastapi import APIRouter, HTTPException

from ..schemas.session import SessionCreate, SessionInfo
from ..services.session_service import session_service

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.post("", response_model=SessionInfo, status_code=201)
def create_session(payload: SessionCreate) -> SessionInfo:
    """Create a new inference session for the selected video."""
    try:
        return session_service.create_session(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/{session_id}", response_model=SessionInfo)
def get_session(session_id: str) -> SessionInfo:
    session = session_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.delete("/{session_id}", status_code=204)
def delete_session(session_id: str) -> None:
    if not session_service.get_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    session_service.remove_session(session_id)
