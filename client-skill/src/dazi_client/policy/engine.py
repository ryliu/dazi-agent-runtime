"""Structured disclosure-policy evaluation."""

from __future__ import annotations

from dazi_shared.enums import (
    Audience,
    DisclosureStage,
    FieldClass,
    OverrideClass,
    PolicyAction,
    TransformKind,
)
from dazi_shared.policy import DisclosurePolicy, PolicyDecision, PolicyDecisionInput


class PolicyEngine:
    def evaluate(self, policy: DisclosurePolicy, request: PolicyDecisionInput) -> PolicyDecision:
        hard_redline = policy.hard_redlines.get(request.field_class)
        if hard_redline == PolicyAction.DENY:
            return PolicyDecision(
                action=PolicyAction.DENY,
                reason_code=f"hard_redline:{request.field_class.value}",
                override_class=OverrideClass.POLICY_EDIT_REQUIRED,
                decision_inbox_entry_required=True,
            )
        for rule in policy.rules:
            if rule.field_class != request.field_class:
                continue
            if rule.field_name and rule.field_name != request.field_name:
                continue
            if rule.audiences and request.audience not in rule.audiences:
                continue
            if rule.stages and request.stage not in rule.stages:
                continue
            if rule.purposes and request.purpose not in rule.purposes:
                continue
            return PolicyDecision(
                action=rule.action,
                transform=rule.transform,
                reason_code=rule.reason_code,
                approval_prompt_required=rule.approval_required,
                override_class=(
                    OverrideClass.ONE_SHOT_APPROVAL
                    if rule.approval_required
                    else OverrideClass.NONE
                ),
                decision_inbox_entry_required=rule.approval_required
                or rule.action == PolicyAction.DENY,
            )
        return self._default_decision(request)

    def _default_decision(self, request: PolicyDecisionInput) -> PolicyDecision:
        if request.field_class == FieldClass.SECRET_MATERIAL:
            return PolicyDecision(
                action=PolicyAction.DENY,
                reason_code="secret_material_denied",
                override_class=OverrideClass.POLICY_EDIT_REQUIRED,
                decision_inbox_entry_required=True,
            )
        if request.field_class == FieldClass.DIRECT_IDENTIFIER:
            if request.audience == Audience.CLOUD:
                return PolicyDecision(
                    action=PolicyAction.DENY,
                    reason_code="direct_identifier_cloud_denied",
                    override_class=OverrideClass.POLICY_EDIT_REQUIRED,
                    decision_inbox_entry_required=True,
                )
            return PolicyDecision(
                action=PolicyAction.APPROVAL_ONLY,
                reason_code="direct_identifier_requires_approval",
                approval_prompt_required=True,
                override_class=OverrideClass.ONE_SHOT_APPROVAL,
                decision_inbox_entry_required=True,
            )
        if request.field_class == FieldClass.QUASI_IDENTIFIER:
            if request.stage in {DisclosureStage.PUBLISHED, DisclosureStage.FIT_CHECK}:
                return PolicyDecision(
                    action=PolicyAction.TRANSFORM,
                    transform=TransformKind.REGION_ONLY,
                    reason_code="quasi_identifier_transform",
                )
        if (
            request.field_class == FieldClass.SENSITIVE_SPECIAL
            and request.audience == Audience.CLOUD
        ):
            return PolicyDecision(
                action=PolicyAction.DENY,
                reason_code="sensitive_special_cloud_denied",
                override_class=OverrideClass.POLICY_EDIT_REQUIRED,
                decision_inbox_entry_required=True,
            )
        if request.field_class == FieldClass.CONTACT_ROUTE:
            if request.stage in {DisclosureStage.PROPOSAL, DisclosureStage.CONNECTED}:
                return PolicyDecision(
                    action=PolicyAction.APPROVAL_ONLY,
                    reason_code="contact_route_requires_approval",
                    approval_prompt_required=True,
                    override_class=OverrideClass.ONE_SHOT_APPROVAL,
                    decision_inbox_entry_required=True,
                )
            return PolicyDecision(
                action=PolicyAction.DENY,
                reason_code="contact_route_too_early",
                override_class=OverrideClass.POLICY_EDIT_REQUIRED,
                decision_inbox_entry_required=True,
            )
        return PolicyDecision(action=PolicyAction.EXACT, reason_code="default_allow")

    def transform_value(self, transform: TransformKind | None, value: str) -> str:
        if transform is None:
            return value
        if transform == TransformKind.REGION_ONLY:
            return value.split(",")[0]
        if transform == TransformKind.AGE_BUCKET:
            return "adult"
        if transform == TransformKind.SUMMARY:
            return value[:120]
        if transform == TransformKind.ALIAS:
            return "alias"
        if transform == TransformKind.INVITE_LINK:
            return "invite_link_available_on_approval"
        if transform == TransformKind.HASH_ONLY:
            import hashlib

            return hashlib.sha256(value.encode("utf-8")).hexdigest()
        return value
