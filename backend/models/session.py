"""Session models."""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class SessionCreate(BaseModel):
    """Request to create a new session."""
    nickname: Optional[str] = Field(default="朋友", max_length=20, description="User's preferred name")
    response_style: Optional[str] = Field(
        default="warm",
        pattern="^(warm|professional|brief)$",
        description="Agent response style"
    )


class SessionInfo(BaseModel):
    """Summary info for session listing."""
    session_id: str
    created_at: datetime
    updated_at: datetime
    last_message: Optional[str] = None
    message_count: int = 0
    user_nickname: str = "朋友"


class SessionDetail(BaseModel):
    """Full session detail including message history."""
    session_id: str
    created_at: datetime
    updated_at: datetime
    metadata: dict
    messages: List[dict] = []
    compressed_summary: Optional[str] = None


class SessionDeleteResponse(BaseModel):
    """Response after deleting a session."""
    status: str
    session_id: str
