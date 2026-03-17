"""Disclosure policy schemas and decision contracts."""

from pydantic import BaseModel, Field

from .enums import (
    Audience,
    DisclosurePurpose,
    DisclosureStage,
    FieldClass,
    OverrideClass,
    PolicyAction,
    TransformKind,
)


class DisclosureRule(BaseModel):
    field_name: str | None = None
    field_class: FieldClass
    audiences: list[Audience] = Field(default_factory=list)
    stages: list[DisclosureStage] = Field(default_factory=list)
    purposes: list[DisclosurePurpose] = Field(default_factory=list)
    action: PolicyAction
    transform: TransformKind | None = None
    approval_required: bool = False
    reason_code: str


class DisclosurePolicy(BaseModel):
    rules: list[DisclosureRule] = Field(default_factory=list)
    hard_redlines: dict[FieldClass, PolicyAction] = Field(default_factory=dict)


class PolicyDecisionInput(BaseModel):
    field_name: str
    field_class: FieldClass
    audience: Audience
    stage: DisclosureStage
    purpose: DisclosurePurpose
    domain: str | None = None
    value: str | None = None
    session_context: dict[str, str] = Field(default_factory=dict)
    user_approval_state: dict[str, str] = Field(default_factory=dict)


class PolicyDecision(BaseModel):
    action: PolicyAction
    transform: TransformKind | None = None
    retention: str = "local_only"
    audit_required: bool = True
    reason_code: str
    approval_prompt_required: bool = False
    override_class: OverrideClass = OverrideClass.NONE
    decision_inbox_entry_required: bool = False


class ApprovalRequest(BaseModel):
    fields: list[str]
    audience: Audience
    stage: DisclosureStage
    purpose: DisclosurePurpose
    summary: str
