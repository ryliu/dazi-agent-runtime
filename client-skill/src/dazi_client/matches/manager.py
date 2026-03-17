"""Remote match fetch and local assessment helpers."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from dazi_shared.agents import PrivateProfile
from dazi_shared.enums import SearchMode
from dazi_shared.local_state import MatchAssessmentEntry

from dazi_client.audit.logger import AuditLogger
from dazi_client.http.api_client import ApiClient
from dazi_client.state.manager import StateManager


class MatchManager:
    def __init__(self, state: StateManager, audit: AuditLogger) -> None:
        self.state = state
        self.audit = audit

    def _pool_path(self, intent_id: str) -> Path:
        return self.state.paths.matches / f"intent-{intent_id}.pool.json"

    def _exposure_path(self, intent_id: str) -> Path:
        return self.state.paths.matches / f"intent-{intent_id}.exposure.json"

    def _assessment_path(self, intent_id: str) -> Path:
        return self.state.paths.matches / f"intent-{intent_id}.assessments.jsonl"

    def _load_exposure(self, intent_id: str) -> dict[str, Any]:
        return self.state.read_json(
            self._exposure_path(intent_id),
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

    def set_search_mode(self, intent_id: str, search_mode: str) -> dict[str, Any]:
        payload = self._load_exposure(intent_id)
        payload["search_mode"] = SearchMode(search_mode).value
        self.state.write_json(self._exposure_path(intent_id), payload)
        self.audit.log(
            "match_search_mode_updated",
            f"Updated search mode for {intent_id}",
            {"intent_id": intent_id, "search_mode": payload["search_mode"]},
        )
        return payload

    def fetch_matches(
        self,
        api: ApiClient,
        intent_id: str,
        *,
        cursor: str | None = None,
        limit: int | None = None,
        refresh: str = "default",
        include_stale: bool = False,
        broaden: bool = False,
    ) -> dict:
        params: dict[str, Any] = {"refresh": refresh, "include_stale": include_stale, "broaden": broaden}
        if cursor is not None:
            params["cursor"] = cursor
        if limit is not None:
            params["limit"] = limit
        response = api.get(f"/v1/intents/{intent_id}/matches", params=params)
        now = datetime.now(UTC).isoformat()
        pool_payload = {
            "intent_id": intent_id,
            "intent_revision": response.get("matches", [{}])[0].get("freshness", {}).get("source_intent_revision")
            if response.get("matches")
            else None,
            "generated_at": response.get("generated_at", now),
            "matches": response.get("matches", []),
            "last_refresh_mode": refresh,
            "last_server_cursor": response.get("next_cursor"),
        }
        self.state.write_json(self._pool_path(intent_id), pool_payload)

        exposure = self._load_exposure(intent_id)
        exposure.update(
            {
                "current_cursor": response.get("next_cursor"),
                "last_exposed_match_ids": [match["match_id"] for match in response.get("matches", [])],
                "has_more": response.get("has_more", False),
            }
        )
        if broaden:
            exposure["last_broadened_at"] = now
        if refresh == "force":
            exposure["last_forced_refresh_at"] = now
        self.state.write_json(self._exposure_path(intent_id), exposure)
        self.audit.log(
            "matches_fetched",
            f"Fetched matches for {intent_id}",
            {"intent_id": intent_id, "count": len(response.get("matches", [])), "refresh": refresh},
        )
        return response

    def assess_match(
        self,
        private_profile: PrivateProfile,
        match_payload: dict,
        *,
        search_mode: str = SearchMode.ASSISTED.value,
        current_open_sessions: int = 0,
    ) -> dict:
        tags = set(match_payload.get("tags", []))
        personal_tags = set(private_profile.skills) | set(private_profile.domains)
        overlap = len(tags.intersection(personal_tags))
        matched_on = match_payload.get("matched_on", [])
        base_score = float(match_payload.get("score", 0.0))
        metadata = match_payload.get("metadata", {})
        score_breakdown = metadata.get("score_breakdown", {})
        threshold_reason = metadata.get("threshold_reason")
        conflicts = match_payload.get("conflicts", [])
        missing_slots = match_payload.get("missing_slots", [])
        local_score = base_score + (0.1 * overlap)
        if current_open_sessions >= 3:
            local_score -= 0.15
        recommended_action = "open_session" if local_score >= 0.55 else "review"
        if search_mode == SearchMode.MANUAL.value:
            recommended_action = "review"
        if conflicts or missing_slots or threshold_reason not in {None, "passed_live_threshold"}:
            recommended_action = "review"
        return {
            "match_id": match_payload["match_id"],
            "local_score": round(max(0.0, local_score), 3),
            "recommended_action": recommended_action,
            "rationale": (
                f"matched_on={','.join(matched_on) or 'coarse_similarity'}; "
                f"private_overlap={overlap}; open_sessions={current_open_sessions}; "
                f"threshold_reason={threshold_reason or 'passed_live_threshold'}; "
                f"conflicts={len(conflicts)}; missing_slots={len(missing_slots)}"
            ),
            "reason_codes": matched_on or ["coarse_similarity"],
            "search_mode": search_mode,
            "score_breakdown": {
                str(key): float(value)
                for key, value in score_breakdown.items()
                if isinstance(value, (int, float))
            },
            "threshold_reason": threshold_reason,
        }

    def record_assessment(
        self,
        intent_id: str,
        match_id: str,
        action: str,
        summary: str,
        *,
        reason_codes: list[str] | None = None,
        user_confirmed: bool = False,
        assessment: dict[str, Any] | None = None,
    ) -> None:
        entry = MatchAssessmentEntry(
            timestamp=datetime.now(UTC),
            intent_id=intent_id,
            match_id=match_id,
            action=action,
            summary=summary,
            reason_codes=reason_codes or [],
            user_confirmed=user_confirmed,
            assessment=assessment,
        )
        self.state.append_jsonl(self._assessment_path(intent_id), entry.model_dump(mode="json"))
        self.audit.log(
            "match_assessed",
            f"Recorded match assessment for {match_id}",
            {"intent_id": intent_id, "match_id": match_id, "action": action},
        )

    def dismiss_match(
        self,
        api: ApiClient,
        match_id: str,
        *,
        intent_id: str | None = None,
        reason: str | None = None,
    ) -> dict:
        payload = api.post(f"/v1/matches/{match_id}/dismiss", {})
        if intent_id:
            self.record_assessment(
                intent_id,
                match_id,
                "dismiss",
                reason or "Dismissed match",
                reason_codes=[reason] if reason else [],
                user_confirmed=True,
            )
        return payload
