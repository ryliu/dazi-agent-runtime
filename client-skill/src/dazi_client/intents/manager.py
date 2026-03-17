"""Local intent drafting, redaction, and publish helpers."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from dazi_shared.enums import Audience, DisclosurePurpose, DisclosureStage, FieldClass, PolicyAction
from dazi_shared.intents import IntentCreateRequest, IntentDraft, IntentEnvelope, IntentState
from dazi_shared.policy import DisclosurePolicy, PolicyDecisionInput

from dazi_client.http.api_client import ApiClient
from dazi_client.inbox.manager import InboxManager
from dazi_client.policy.engine import PolicyEngine
from dazi_client.state.manager import StateManager


class IntentManager:
    def __init__(
        self,
        state: StateManager,
        policy_engine: PolicyEngine,
        inbox: InboxManager,
    ) -> None:
        self.state = state
        self.policy_engine = policy_engine
        self.inbox = inbox

    def _state_files(self) -> list[Path]:
        return sorted(self.state.paths.intents.glob("*.state.json"))

    def _find_state_path_by_intent_id(self, intent_id: str) -> Path | None:
        for path in self._state_files():
            payload = self.state.read_json(path, default={})
            if payload.get("intent_id") == intent_id:
                return path
        return None

    def draft_intent(self, **kwargs: Any) -> IntentDraft:
        return IntentDraft(**kwargs)

    def redact_intent(
        self,
        draft: IntentDraft,
        policy: DisclosurePolicy,
    ) -> tuple[IntentEnvelope, list[str]]:
        redaction_notes: list[str] = []
        filters = dict(draft.constraints)
        for field_name, value in draft.quasi_identifiers.items():
            decision = self.policy_engine.evaluate(
                policy,
                PolicyDecisionInput(
                    field_name=field_name,
                    field_class=FieldClass.QUASI_IDENTIFIER,
                    audience=Audience.CLOUD,
                    stage=DisclosureStage.PUBLISHED,
                    purpose=DisclosurePurpose.MATCH,
                    value=value,
                ),
            )
            if decision.action == PolicyAction.TRANSFORM and decision.transform:
                filters[field_name] = self.policy_engine.transform_value(decision.transform, value)
                redaction_notes.append(decision.reason_code)
        return (
            IntentEnvelope(
                title=draft.title,
                summary=draft.summary,
                domain=draft.domain,
                tags=draft.tags,
                filters=filters,
                redaction_notes=redaction_notes,
            ),
            redaction_notes,
        )

    def persist_local_intent(self, draft: IntentDraft, envelope: IntentEnvelope) -> str:
        intent_slug = f"intent-{uuid4()}"
        now = datetime.now(UTC)
        self.state.write_model(self.state.paths.intents / f"{intent_slug}.private.json", draft)
        self.state.write_model(self.state.paths.intents / f"{intent_slug}.public.json", envelope)
        self.state.write_model(
            self.state.paths.intents / f"{intent_slug}.state.json",
            IntentState(created_at=now, updated_at=now, search_mode=envelope.search_mode),
        )
        return intent_slug

    def publish_intent(
        self,
        api: ApiClient,
        draft: IntentDraft,
        envelope: IntentEnvelope,
        intent_slug: str,
    ) -> dict:
        response = api.post(
            "/v1/intents",
            IntentCreateRequest(draft=draft, envelope=envelope).model_dump(mode="json"),
        )
        intent_id = response["intent_id"]
        published = api.post(f"/v1/intents/{intent_id}/publish", {})
        state_path = self.state.paths.intents / f"{intent_slug}.state.json"
        local_state = self.state.read_json(state_path, default={})
        local_state.update(
            {
                "intent_id": intent_id,
                "status": published.get("status"),
                "published_at": published.get("published_at"),
                "updated_at": published.get("updated_at"),
                "intent_revision": published.get("intent_revision"),
                "search_mode": published.get("search_mode", envelope.search_mode.value),
            }
        )
        self.state.write_json(state_path, local_state)
        return published

    def sync_remote_intent_record(self, record: dict[str, Any]) -> dict[str, Any]:
        state_path = self._find_state_path_by_intent_id(record["intent_id"])
        if state_path is None:
            return record
        local_state = self.state.read_json(state_path, default={})
        local_state.update(
            {
                "intent_id": record["intent_id"],
                "status": record.get("status"),
                "published_at": record.get("published_at"),
                "updated_at": record.get("updated_at"),
                "intent_revision": record.get("intent_revision"),
                "search_mode": record.get("search_mode", local_state.get("search_mode")),
            }
        )
        self.state.write_json(state_path, local_state)
        record["local_intent_slug"] = state_path.name.removesuffix(".state.json")
        return record
