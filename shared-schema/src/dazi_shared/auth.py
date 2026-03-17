"""Authentication, registration, and identity-claim schemas."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class AuthChallengeRequest(BaseModel):
    purpose: Literal["register", "token", "claim", "rotate"]
    agent_id: UUID | None = None
    public_signing_key: str | None = None


class AuthChallengeResponse(BaseModel):
    challenge_id: UUID
    challenge: str
    expires_at: datetime


class AuthTokenRequest(BaseModel):
    challenge_id: UUID
    signature: str


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    agent_id: UUID


class RegisterAgentRequest(BaseModel):
    challenge_id: UUID
    signature: str
    public_signing_key: str
    public_encryption_key: str
    recovery_public_key: str
    device_label: str | None = None


class ClaimAgentRequest(BaseModel):
    challenge_id: UUID
    signature: str
    agent_id: UUID
    new_public_signing_key: str
    new_public_encryption_key: str
    recovery_public_key: str | None = None
    device_label: str | None = None


class RotateKeysRequest(BaseModel):
    new_public_signing_key: str
    new_public_encryption_key: str
    recovery_public_key: str | None = None


class AgentIdentityResponse(BaseModel):
    agent_id: UUID
    public_signing_key: str
    public_encryption_key: str
    recovery_public_key: str
    created_at: datetime
    updated_at: datetime
