"""Connection schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from .enums import ConnectionMode, ConnectionStatus


class ConnectionCreate(BaseModel):
    proposal_id: UUID
    mode: ConnectionMode = ConnectionMode.RELAY_ONLY
    sealed_contact_payload: str | None = None


class ConnectionModeChange(BaseModel):
    mode: ConnectionMode
    sealed_contact_payload: str | None = None


class ConnectionMessageCreate(BaseModel):
    body: str | None = None
    ciphertext: str | None = None
    metadata: dict[str, str] = Field(default_factory=dict)


class ConnectionRecord(BaseModel):
    connection_id: UUID
    session_id: UUID
    proposal_id: UUID
    agent_a_id: UUID
    agent_b_id: UUID
    status: ConnectionStatus
    mode: ConnectionMode
    created_at: datetime
    updated_at: datetime


class ConnectionListResponse(BaseModel):
    connections: list[ConnectionRecord]
