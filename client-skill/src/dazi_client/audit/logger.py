"""Append-only local audit logging."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from dazi_shared.local_state import AuditEvent

from dazi_client.state.manager import StateManager


class AuditLogger:
    def __init__(self, state: StateManager) -> None:
        self.state = state
        self.path = self.state.paths.audit / "actions.jsonl"

    def log(
        self, event_type: str, summary: str, metadata: dict[str, str] | None = None
    ) -> AuditEvent:
        serialized_metadata = {key: str(value) for key, value in (metadata or {}).items()}
        event = AuditEvent(
            event_id=uuid4(),
            event_type=event_type,
            created_at=datetime.now(UTC),
            summary=summary,
            metadata=serialized_metadata,
        )
        self.state.append_jsonl(self.path, event.model_dump(mode="json"))
        return event
