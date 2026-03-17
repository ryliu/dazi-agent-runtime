"""Session, message, and ack schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from .enums import SessionStage, SessionStatus


class SessionMessage(BaseModel):
    message_id: UUID
    session_id: UUID
    sender_agent_id: UUID
    stage: SessionStage
    body: str | None = None
    ciphertext: str | None = None
    metadata: dict[str, str] = Field(default_factory=dict)
    created_at: datetime


class SessionMessageCreate(BaseModel):
    body: str | None = None
    ciphertext: str | None = None
    metadata: dict[str, str] = Field(default_factory=dict)


class MessageAckRequest(BaseModel):
    message_ids: list[UUID] = Field(default_factory=list)


class NegotiationSession(BaseModel):
    session_id: UUID
    agent_a_id: UUID
    agent_b_id: UUID
    source_match_id: UUID | None = None
    stage: SessionStage = SessionStage.FIT_CHECK
    status: SessionStatus = SessionStatus.OPEN
    created_at: datetime
    updated_at: datetime
    closed_reason: str | None = None


class SessionListResponse(BaseModel):
    sessions: list[NegotiationSession]


class SessionMessagesResponse(BaseModel):
    messages: list[SessionMessage]


class SessionCloseRequest(BaseModel):
    reason: str
