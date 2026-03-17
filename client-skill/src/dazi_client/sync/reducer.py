"""Sync event reducer for local state and inbox updates."""

from __future__ import annotations

from dazi_shared.enums import DecisionEntryType, OverrideClass, SearchMode, SyncEventType

from dazi_client.audit.logger import AuditLogger
from dazi_client.inbox.manager import InboxManager
from dazi_client.state.manager import StateManager


class SyncReducer:
    def __init__(self, state: StateManager, inbox: InboxManager, audit: AuditLogger) -> None:
        self.state = state
        self.inbox = inbox
        self.audit = audit

    def _reconcile_match_event(self, event: dict) -> str:
        payload = event.get("payload", {})
        intent_id = payload.get("source_intent_id")
        if not intent_id:
            return SearchMode.ASSISTED.value
        exposure_path = self.state.paths.matches / f"intent-{intent_id}.exposure.json"
        exposure = self.state.read_json(
            exposure_path,
            default={
                "intent_id": intent_id,
                "search_mode": SearchMode.ASSISTED.value,
                "current_cursor": None,
                "last_exposed_match_ids": [],
                "last_broadened_at": None,
                "last_forced_refresh_at": None,
                "last_reconciliation_event_id": None,
                "has_more": False,
            },
        )
        search_mode = exposure.get("search_mode", SearchMode.ASSISTED.value)
        exposure["last_reconciliation_event_id"] = event["event_id"]
        match_id = payload.get("match_id")
        if event["event_type"] == SyncEventType.INTENT_MATCH_INVALIDATED.value and match_id:
            exposure["last_exposed_match_ids"] = [
                existing for existing in exposure.get("last_exposed_match_ids", []) if existing != match_id
            ]
        self.state.write_json(exposure_path, exposure)
        return search_mode

    def apply(self, event: dict) -> None:
        event_type = SyncEventType(event["event_type"])
        if event_type == SyncEventType.INTENT_MATCH_FOUND:
            search_mode = self._reconcile_match_event(event)
            if search_mode != SearchMode.MANUAL.value:
                self.inbox.add_entry(
                    entry_type=DecisionEntryType.APPROVAL_REQUIRED,
                    summary="New candidate match found",
                    related_entity_type="match",
                    related_entity_id=event["related_entity_id"],
                    actionable=True,
                )
        elif event_type in {
            SyncEventType.INTENT_MATCH_REFRESHED,
            SyncEventType.INTENT_MATCH_INVALIDATED,
        }:
            search_mode = self._reconcile_match_event(event)
            if (
                event_type == SyncEventType.INTENT_MATCH_INVALIDATED
                and search_mode != SearchMode.MANUAL.value
            ):
                self.inbox.add_entry(
                    entry_type=DecisionEntryType.APPROVAL_REQUIRED,
                    summary="A previously exposed match is no longer actionable",
                    related_entity_type="match",
                    related_entity_id=event["related_entity_id"],
                )
        elif event_type == SyncEventType.PROPOSAL_RECEIVED:
            self.inbox.add_entry(
                entry_type=DecisionEntryType.PROPOSAL_RECEIVED,
                summary="A new proposal requires review",
                related_entity_type="proposal",
                related_entity_id=event["related_entity_id"],
                actionable=True,
            )
        elif event_type == SyncEventType.PROPOSAL_DECIDED:
            self.inbox.add_entry(
                entry_type=DecisionEntryType.PROPOSAL_DECIDED,
                summary="A proposal decision was received",
                related_entity_type="proposal",
                related_entity_id=event["related_entity_id"],
            )
        elif event_type == SyncEventType.SESSION_CLOSED:
            self.inbox.add_entry(
                entry_type=DecisionEntryType.SESSION_CLOSED,
                summary="A session was closed",
                related_entity_type="session",
                related_entity_id=event["related_entity_id"],
                override_class=OverrideClass.NONE,
            )
        elif (
            event_type == SyncEventType.CONNECTION_MODE_CHANGED
            and event.get("payload", {}).get("status") == "blocked"
        ):
            self.inbox.add_entry(
                entry_type=DecisionEntryType.CONNECTION_BLOCKED,
                summary="A connection was blocked",
                related_entity_type="connection",
                related_entity_id=event["related_entity_id"],
            )
        self.audit.log(
            "sync_event_applied",
            f"Applied sync event {event['event_type']}",
            {"event_id": event["event_id"]},
        )
