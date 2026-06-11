"""Report models."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ReportGenerateRequest(BaseModel):
    """Request to generate a counseling summary report."""
    session_id: str = Field(..., description="Session to generate report for")
    report_type: Optional[str] = Field(
        default="summary",
        pattern="^(summary|detailed)$",
        description="Report detail level"
    )


class ReportResponse(BaseModel):
    """Counseling summary report response."""
    report_id: str
    session_id: str
    content: str
    report_type: str
    created_at: datetime = Field(default_factory=datetime.now)
