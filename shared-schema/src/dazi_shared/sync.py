"""Sync request, response, and event-envelope schemas."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from .enums import SyncEventType


class SendSessionMessageAction(BaseModel):
    action_type: Literal["send_session_message"] = "send_session_message"
    session_id: UUID
    body: str | None = None
    ciphertext: str | None = None


class DecideProposalAction(BaseModel):
    action_type: Literal["decide_proposal"] = "decide_proposal"
    proposal_id: UUID
    decision: Literal["accept", "reject"]
    reason: str | None = None


OutboundAction = SendSessionMessageAction | DecideProposalAction


class SyncEvent(BaseModel):
    event_id: UUID
    event_type: SyncEventType
    occurred_at: datetime
    cursor: int
    related_entity_type: str
    related_entity_id: UUID
    payload: dict[str, object] = Field(default_factory=dict)


class SyncRequest(BaseModel):
    after_cursor: int = 0
    ack_message_ids: list[UUID] = Field(default_factory=list)
    ack_event_ids: list[UUID] = Field(default_factory=list)
    outbound_actions: list[OutboundAction] = Field(default_factory=list)


class SyncResponse(BaseModel):
    next_cursor: int
    events: list[SyncEvent] = Field(default_factory=list)
    redelivered_event_ids: list[UUID] = Field(default_factory=list)
    server_time: datetime
