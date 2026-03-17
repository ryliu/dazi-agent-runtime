"""Decision inbox persistence and append-only event helpers."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Literal, overload
from uuid import UUID, uuid4

from dazi_shared.enums import DecisionEntryState, DecisionEntryType, OverrideClass
from dazi_shared.local_state import DecisionInboxEntry

from dazi_client.state.manager import StateManager


class InboxManager:
    def __init__(self, state: StateManager) -> None:
        self.state = state
        self.path = self.state.paths.inbox / "decisions.jsonl"

    def add_entry(
        self,
        entry_type: DecisionEntryType,
        summary: str,
        related_entity_type: str,
        related_entity_id: str | UUID | None = None,
        reason_code: str | None = None,
        override_class: OverrideClass = OverrideClass.NONE,
        actionable: bool = False,
    ) -> DecisionInboxEntry:
        now = datetime.now(UTC)
        parsed_related_entity_id = (
            UUID(related_entity_id) if isinstance(related_entity_id, str) else related_entity_id
        )
        entry = DecisionInboxEntry(
            entry_id=uuid4(),
            entry_type=entry_type,
            state=DecisionEntryState.OPEN,
            related_entity_type=related_entity_type,
            related_entity_id=parsed_related_entity_id,
            reason_code=reason_code,
            summary=summary,
            override_class=override_class,
            actionable=actionable,
            created_at=now,
            updated_at=now,
        )
        self.state.append_jsonl(self.path, entry.model_dump(mode="json"))
        return entry

    def resolve_entry(
        self,
        entry_id: str | UUID,
        state: DecisionEntryState,
        summary: str | None = None,
    ) -> DecisionInboxEntry:
        latest = self.get_entry(entry_id)
        if latest is None:
            raise RuntimeError(f"Inbox entry {entry_id} was not found")
        now = datetime.now(UTC)
        resolved = DecisionInboxEntry(
            **{
                **latest.model_dump(mode="json"),
                "entry_id": str(latest.entry_id),
                "state": state.value,
                "summary": summary or latest.summary,
                "updated_at": now.isoformat(),
            }
        )
        self.state.append_jsonl(self.path, resolved.model_dump(mode="json"))
        return resolved

    def get_entry(self, entry_id: str | UUID) -> DecisionInboxEntry | None:
        lookup = str(entry_id)
        for entry in self.list_entries(as_models=True):
            if str(entry.entry_id) == lookup:
                return entry
        return None

    @overload
    def list_entries(self, as_models: Literal[True]) -> list[DecisionInboxEntry]: ...

    @overload
    def list_entries(self, as_models: Literal[False] = False) -> list[dict[str, object]]: ...

    def list_entries(
        self,
        as_models: bool = False,
    ) -> list[dict[str, object]] | list[DecisionInboxEntry]:
        if not self.path.exists():
            return []
        entries: dict[str, DecisionInboxEntry] = {}
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line:
                continue
            entry = DecisionInboxEntry(**json.loads(line))
            entries[str(entry.entry_id)] = entry
        ordered = sorted(entries.values(), key=lambda item: item.updated_at, reverse=True)
        if as_models:
            return ordered
        return [entry.model_dump(mode="json") for entry in ordered]
