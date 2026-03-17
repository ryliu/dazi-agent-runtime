"""Report and feedback schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from .enums import ModerationState, ReportStatus


class ReportCreate(BaseModel):
    subject_agent_id: UUID
    session_id: UUID | None = None
    proposal_id: UUID | None = None
    category: str
    description: str
    metadata: dict[str, str] = Field(default_factory=dict)


class FeedbackCreate(BaseModel):
    session_id: UUID | None = None
    connection_id: UUID | None = None
    summary: str


class ReportRecord(BaseModel):
    report_id: UUID
    reporter_agent_id: UUID
    subject_agent_id: UUID
    session_id: UUID | None = None
    status: ReportStatus
    moderation_state: ModerationState = ModerationState.NONE
    created_at: datetime
    updated_at: datetime
