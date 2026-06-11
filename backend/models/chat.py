"""Chat request/response models."""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Request body for sending a chat message."""
    session_id: str = Field(..., description="Session UUID for conversation continuity")
    message: str = Field(..., min_length=1, max_length=4000, description="User message")
    stream: bool = Field(default=False, description="Enable SSE streaming response")


class ToolCallInfo(BaseModel):
    """Info about a tool invocation during the ReAct cycle."""
    tool_name: str
    query: Optional[str] = None
    result_summary: str


class ChatResponse(BaseModel):
    """Non-streaming chat response."""
    reply: str
    session_id: str
    tool_calls_made: List[ToolCallInfo] = []
    thinking_rounds: int = 0
    timestamp: datetime = Field(default_factory=datetime.now)


class StreamChunk(BaseModel):
    """A single chunk in an SSE stream."""
    type: str  # "thinking", "tool_call", "token", "done", "error"
    content: str = ""
    metadata: Optional[dict] = None
