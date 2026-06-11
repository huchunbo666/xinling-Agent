"""Session management API endpoints."""
import logging

from fastapi import APIRouter, HTTPException

from backend.models.session import (
    SessionCreate,
    SessionInfo,
    SessionDetail,
    SessionDeleteResponse,
)
from backend.session.manager import get_session_manager

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/sessions", response_model=list[SessionInfo])
async def list_sessions():
    """List all sessions with summary information."""
    session_mgr = get_session_manager()
    sessions = session_mgr.list_all()
    return [SessionInfo(**s) for s in sessions]


@router.post("/sessions", response_model=dict)
async def create_session(request: SessionCreate):
    """Create a new conversation session.

    Optionally set a nickname and response style preference.
    """
    session_mgr = get_session_manager()
    session = session_mgr.create(
        nickname=request.nickname or "朋友",
        response_style=request.response_style or "warm",
    )
    return {
        "session_id": session["session_id"],
        "created_at": session["created_at"],
    }


@router.get("/sessions/{session_id}", response_model=SessionDetail)
async def get_session(session_id: str):
    """Get full session details including message history."""
    session_mgr = get_session_manager()
    session = session_mgr.get(session_id)

    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    return SessionDetail(
        session_id=session["session_id"],
        created_at=session.get("created_at", ""),
        updated_at=session.get("updated_at", ""),
        metadata=session.get("metadata", {}),
        messages=session.get("messages", []),
        compressed_summary=session.get("compressed_summary"),
    )


@router.delete("/sessions/{session_id}", response_model=SessionDeleteResponse)
async def delete_session(session_id: str):
    """Delete a session and its message history."""
    session_mgr = get_session_manager()
    success = session_mgr.delete(session_id)

    if not success:
        raise HTTPException(status_code=404, detail="Session not found")

    return SessionDeleteResponse(status="deleted", session_id=session_id)
