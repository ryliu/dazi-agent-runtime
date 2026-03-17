"""Command-line runtime for the DAZI local skill."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dazi_shared.agents import PrivateProfile, PublicAgentCard
from dazi_shared.enums import (
    Audience,
    DecisionEntryState,
    DecisionEntryType,
    DisclosurePurpose,
    DisclosureStage,
    FieldClass,
    OverrideClass,
    PolicyAction,
    SearchMode,
)
from dazi_shared.intents import IntentDraft
from dazi_shared.policy import DisclosurePolicy, PolicyDecisionInput

from dazi_client.audit.logger import AuditLogger
from dazi_client.connections.manager import ConnectionManager
from dazi_client.config import config
from dazi_client.http.api_client import ApiClient
from dazi_client.identity.manager import IdentityManager
from dazi_client.inbox.manager import InboxManager
from dazi_client.intents.manager import IntentManager
from dazi_client.matches.manager import MatchManager
from dazi_client.policy.engine import PolicyEngine
from dazi_client.profile.manager import ProfileManager
from dazi_client.proposals.manager import ProposalManager
from dazi_client.sessions.manager import SessionManager
from dazi_client.state.manager import StateManager
from dazi_client.sync.client import SyncClient
from dazi_client.sync.reducer import SyncReducer
from dazi_client.trust.cache import TrustCacheManager


def _json_default(value: Any) -> str:
    return str(value)


def _print(payload: Any) -> None:
    print(json.dumps(payload, indent=2, default=_json_default))


def _load_json(path: str) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _build_model(path: str, model_cls: Any) -> Any:
    return model_cls(**_load_json(path))


@dataclass
class RuntimeContext:
    state: StateManager
    audit: AuditLogger
    inbox: InboxManager
    policy_engine: PolicyEngine
    profile_manager: ProfileManager
    intent_manager: IntentManager
    match_manager: MatchManager
    session_manager: SessionManager
    proposal_manager: ProposalManager
    connection_manager: ConnectionManager
    trust_cache: TrustCacheManager
    identity_manager: IdentityManager

    def api(self, api_base_url: str, passphrase: str) -> ApiClient:
        return self.identity_manager.login(api_base_url, passphrase)


def build_runtime(state_root: str | None) -> RuntimeContext:
    state = StateManager(Path(state_root) if state_root else None)
    audit = AuditLogger(state)
    inbox = InboxManager(state)
    policy_engine = PolicyEngine()
    return RuntimeContext(
        state=state,
        audit=audit,
        inbox=inbox,
        policy_engine=policy_engine,
        profile_manager=ProfileManager(state),
        intent_manager=IntentManager(state, policy_engine, inbox),
        match_manager=MatchManager(state, audit),
        session_manager=SessionManager(state, audit),
        proposal_manager=ProposalManager(inbox, audit),
        connection_manager=ConnectionManager(state, audit),
        trust_cache=TrustCacheManager(state, audit),
        identity_manager=IdentityManager(state, audit),
    )


def _require_policy(context: RuntimeContext) -> DisclosurePolicy:
    policy = context.profile_manager.load_policy()
    if policy is None:
        raise RuntimeError("Disclosure policy is missing. Run save-profile first.")
    return policy


def _record_policy_entry(
    context: RuntimeContext,
    action: PolicyAction,
    field_name: str,
    field_class: FieldClass,
    reason_code: str | None,
) -> str | None:
    if action not in {PolicyAction.DENY, PolicyAction.APPROVAL_ONLY}:
        return None
    entry_type = (
        DecisionEntryType.POLICY_DENIED
        if action == PolicyAction.DENY
        else DecisionEntryType.APPROVAL_REQUIRED
    )
    entry = context.inbox.add_entry(
        entry_type=entry_type,
        summary=f"Policy {action.value} for {field_name} ({field_class.value})",
        related_entity_type="policy_decision",
        reason_code=reason_code,
        override_class=(
            OverrideClass.POLICY_EDIT_REQUIRED
            if action == PolicyAction.DENY
            else OverrideClass.ONE_SHOT_APPROVAL
        ),
        actionable=action == PolicyAction.APPROVAL_ONLY,
    )
    return str(entry.entry_id)


def _evaluate_policy(
    context: RuntimeContext,
    field_name: str,
    field_class: FieldClass,
    audience: Audience,
    stage: DisclosureStage,
    purpose: DisclosurePurpose,
    value: str | None,
) -> dict[str, Any]:
    policy = _require_policy(context)
    decision = context.policy_engine.evaluate(
        policy,
        PolicyDecisionInput(
            field_name=field_name,
            field_class=field_class,
            audience=audience,
            stage=stage,
            purpose=purpose,
            value=value,
        ),
    )
    transformed_value = None
    if value is not None and decision.action == PolicyAction.TRANSFORM:
        transformed_value = context.policy_engine.transform_value(decision.transform, value)
    entry_id = None
    if decision.decision_inbox_entry_required:
        entry_id = _record_policy_entry(
            context,
            decision.action,
            field_name,
            field_class,
            decision.reason_code,
        )
    context.audit.log(
        "policy_evaluated",
        f"Evaluated policy for {field_name}",
        {
            "field_class": field_class.value,
            "audience": audience.value,
            "stage": stage.value,
            "purpose": purpose.value,
            "action": decision.action.value,
        },
    )
    payload = decision.model_dump(mode="json")
    payload["field_name"] = field_name
    payload["field_class"] = field_class.value
    if transformed_value is not None:
        payload["transformed_value"] = transformed_value
    if entry_id is not None:
        payload["entry_id"] = entry_id
    return payload


def cmd_init_identity(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    identity = context.identity_manager.initialize(args.passphrase, args.device_label)
    return {
        "status": "initialized",
        "agent_id": identity.agent_id,
        "state_root": str(context.state.paths.root),
        "agent_file": str(context.identity_manager.agent_path),
        "keystore_file": str(context.identity_manager.keystore_path),
        "recovery_file": str(context.identity_manager.recovery_path),
    }


def cmd_register(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    response = context.identity_manager.register(args.api_base_url, args.passphrase)
    return {"status": "registered", **response}


def cmd_save_profile(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    private_profile = _build_model(args.private_file, PrivateProfile)
    public_card = _build_model(args.card_file, PublicAgentCard)
    policy = (
        _build_model(args.policy_file, DisclosurePolicy)
        if args.policy_file
        else DisclosurePolicy()
    )
    context.profile_manager.save_private_profile(private_profile)
    context.profile_manager.save_public_card(public_card)
    context.profile_manager.save_policy(policy)
    card_response = api.put("/v1/agents/me/card", public_card.model_dump(mode="json"))
    context.audit.log("profile_saved", "Saved private profile, public card, and policy")
    return {
        "status": "saved",
        "private_profile_file": str(context.state.paths.profile / "private.json"),
        "public_card_file": str(context.state.paths.profile / "public-card.json"),
        "policy_file": str(context.state.paths.profile / "disclosure-policy.json"),
        "card_response": card_response,
    }


def cmd_publish_intent(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    draft = _build_model(args.intent_file, IntentDraft)
    policy = _require_policy(context)
    envelope, redactions = context.intent_manager.redact_intent(draft, policy)
    intent_slug = context.intent_manager.persist_local_intent(draft, envelope)
    published = context.intent_manager.publish_intent(api, draft, envelope, intent_slug)
    context.audit.log(
        "intent_published",
        f"Published intent {published['intent_id']}",
        {"intent_slug": intent_slug},
    )
    return {
        "status": "published",
        "intent_slug": intent_slug,
        "redaction_notes": redactions,
        "published": published,
    }


def _sync_intent_payload(context: RuntimeContext, payload: dict[str, Any]) -> dict[str, Any]:
    return context.intent_manager.sync_remote_intent_record(payload)


def cmd_list_intents(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    payload = api.get("/v1/intents")
    payload["intents"] = [_sync_intent_payload(context, intent) for intent in payload.get("intents", [])]
    return payload


def cmd_pause_intent(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    payload = api.post(f"/v1/intents/{args.intent_id}/pause", {})
    return {"status": "paused", "intent": _sync_intent_payload(context, payload)}


def cmd_resume_intent(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    payload = api.post(f"/v1/intents/{args.intent_id}/resume", {})
    return {"status": "resumed", "intent": _sync_intent_payload(context, payload)}


def cmd_withdraw_intent(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    payload = api.post(f"/v1/intents/{args.intent_id}/withdraw", {})
    return {"status": "withdrawn", "intent": _sync_intent_payload(context, payload)}


def cmd_close_intent(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    payload = api.post(f"/v1/intents/{args.intent_id}/close", {})
    return {"status": "closed", "intent": _sync_intent_payload(context, payload)}


def cmd_list_matches(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    matches = context.match_manager.fetch_matches(
        api,
        args.intent_id,
        cursor=args.cursor,
        limit=args.limit,
        refresh=args.refresh,
        include_stale=args.include_stale,
        broaden=args.broaden,
    )
    private_profile = context.profile_manager.load_private_profile()
    sessions = api.get("/v1/sessions").get("sessions", [])
    search_mode = context.match_manager._load_exposure(args.intent_id).get(
        "search_mode", SearchMode.ASSISTED.value
    )
    assessments: list[dict[str, Any]] = []
    if private_profile is not None:
        open_session_count = len([session for session in sessions if session.get("status") == "open"])
        for match in matches.get("matches", []):
            assessments.append(
                context.match_manager.assess_match(
                    private_profile,
                    match,
                    search_mode=search_mode,
                    current_open_sessions=open_session_count,
                )
            )
    return {"remote": matches, "local_assessments": assessments, "search_mode": search_mode}


def cmd_dismiss_match(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    payload = context.match_manager.dismiss_match(
        api,
        args.match_id,
        intent_id=args.intent_id,
        reason=args.reason,
    )
    return {"status": "dismissed", "match": payload}


def cmd_set_search_mode(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    payload = context.match_manager.set_search_mode(args.intent_id, args.search_mode)
    return {"status": "updated", "exposure": payload}


def cmd_open_session(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    payload = api.post(
        f"/v1/matches/{args.match_id}/open-session",
        {"initial_message": args.initial_message},
    )
    context.session_manager.sync_session(api, payload["session_id"])
    context.audit.log(
        "session_opened",
        f"Opened session {payload['session_id']}",
        {"match_id": args.match_id},
    )
    if args.intent_id:
        context.match_manager.record_assessment(
            args.intent_id,
            args.match_id,
            "open_session",
            f"Opened session {payload['session_id']}",
            user_confirmed=True,
        )
    return payload


def cmd_send_message(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    message = context.session_manager.send_message(api, args.session_id, args.message)
    context.session_manager.sync_session(api, args.session_id)
    return message


def cmd_sync_once(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    reducer = SyncReducer(context.state, context.inbox, context.audit)
    sync_client = SyncClient(context.state, api, reducer)
    first = sync_client.poll()
    second = sync_client.poll()
    sessions_synced: list[str] = []
    if args.persist_sessions:
        sessions = api.get("/v1/sessions").get("sessions", [])
        for session in sessions:
            context.session_manager.sync_session(api, session["session_id"])
            sessions_synced.append(session["session_id"])
    connections = None
    if args.refresh_connections:
        connections = context.connection_manager.refresh(api)
    trust = None
    if args.refresh_self_trust:
        trust = context.trust_cache.refresh_self(api)
    return {
        "status": "synced",
        "first_poll_events": len(first.get("events", [])),
        "second_poll_events": len(second.get("events", [])),
        "first_next_cursor": first.get("next_cursor"),
        "second_next_cursor": second.get("next_cursor"),
        "sessions_synced": sessions_synced,
        "connections_refreshed": connections is not None,
        "self_trust_refreshed": trust is not None,
    }


def _require_contact_approval(
    context: RuntimeContext,
    field_name: str,
    value: str,
    stage: DisclosureStage,
    audience: Audience,
    human_approved: bool,
) -> None:
    decision_payload = _evaluate_policy(
        context,
        field_name=field_name,
        field_class=FieldClass.CONTACT_ROUTE,
        audience=audience,
        stage=stage,
        purpose=DisclosurePurpose.CONNECT,
        value=value,
    )
    action = PolicyAction(decision_payload["action"])
    if action == PolicyAction.DENY:
        raise RuntimeError(
            f"Policy denied disclosure for {field_name}: {decision_payload.get('reason_code')}"
        )
    if action == PolicyAction.APPROVAL_ONLY and not human_approved:
        raise RuntimeError(
            "Explicit human approval is required before releasing this contact route. "
            "Ask the user, then rerun with --human-approved."
        )
    if action == PolicyAction.APPROVAL_ONLY and human_approved:
        context.audit.log(
            "contact_route_approved",
            f"Human approved release of {field_name}",
            {"field_name": field_name},
        )


def cmd_create_proposal(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    if args.contact_payload:
        _require_contact_approval(
            context,
            field_name=args.contact_field_name,
            value=args.contact_payload,
            stage=DisclosureStage.PROPOSAL,
            audience=Audience.PEER_AGENT,
            human_approved=args.human_approved,
        )
    return context.proposal_manager.create(
        api=api,
        session_id=args.session_id,
        summary=args.summary,
        requested_mode=args.requested_mode,
        contact_payload=args.contact_payload,
        metadata={"human_approved": str(args.human_approved).lower()},
        proposal_type=args.proposal_type,
    )


def cmd_list_proposals(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    params: dict[str, Any] = {}
    if args.direction:
        params["direction"] = args.direction
    if args.state:
        params["state"] = args.state
    if args.session_id:
        params["session_id"] = args.session_id
    return api.get("/v1/proposals", params=params)


def cmd_decide_proposal(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    response = context.proposal_manager.decide(api, args.proposal_id, args.decision, args.reason)
    if args.resolve_entry_id:
        context.inbox.resolve_entry(
            args.resolve_entry_id,
            DecisionEntryState.RESOLVED,
            summary=f"Resolved after proposal decision {args.decision}",
        )
    return response


def cmd_create_connection(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    sealed_contact_payload = None
    if args.contact_payload:
        _require_contact_approval(
            context,
            field_name=args.contact_field_name,
            value=args.contact_payload,
            stage=DisclosureStage.CONNECTED,
            audience=Audience.CONNECTION,
            human_approved=args.human_approved,
        )
        sealed_contact_payload = args.contact_payload
    return context.connection_manager.create(
        api=api,
        proposal_id=args.proposal_id,
        mode=args.mode,
        sealed_contact_payload=sealed_contact_payload,
        local_contact_payload=args.contact_payload,
        passphrase=args.passphrase if args.contact_payload else None,
        peer_agent_id=args.peer_agent_id,
        label=args.label,
    )


def cmd_refresh_connections(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    payload = context.connection_manager.refresh(api)
    if args.include_approved_contacts:
        payload["approved_contacts"] = context.connection_manager.load_approved_contacts(
            args.passphrase
        )
    return payload


def cmd_refresh_trust(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    api = context.api(args.api_base_url, args.passphrase)
    if args.scope == "self":
        return context.trust_cache.refresh_self(api)
    if not args.agent_id:
        raise RuntimeError("--agent-id is required for peer trust refresh")
    return context.trust_cache.refresh_peer(api, args.agent_id)


def cmd_list_inbox(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    return {"entries": context.inbox.list_entries()}


def cmd_resolve_inbox(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    resolved = context.inbox.resolve_entry(
        args.entry_id,
        DecisionEntryState(args.state),
        summary=args.summary,
    )
    context.audit.log(
        "inbox_entry_resolved",
        f"Resolved inbox entry {args.entry_id}",
        {"state": args.state},
    )
    return resolved.model_dump(mode="json")


def cmd_policy_check(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    return _evaluate_policy(
        context,
        field_name=args.field_name,
        field_class=FieldClass(args.field_class),
        audience=Audience(args.audience),
        stage=DisclosureStage(args.stage),
        purpose=DisclosurePurpose(args.purpose),
        value=args.value,
    )


def cmd_status(args: argparse.Namespace) -> dict[str, Any]:
    context = build_runtime(args.state_root)
    files = [
        str(path.relative_to(context.state.paths.root))
        for path in sorted(context.state.paths.root.rglob("*"))
        if path.is_file()
    ]
    sessions_dir = context.state.paths.sessions
    sessions = (
        sorted(path.name for path in sessions_dir.iterdir() if path.is_dir())
        if sessions_dir.exists()
        else []
    )
    return {
        "state_root": str(context.state.paths.root),
        "identity_present": context.identity_manager.agent_path.exists(),
        "private_profile_present": (context.state.paths.profile / "private.json").exists(),
        "public_card_present": (context.state.paths.profile / "public-card.json").exists(),
        "policy_present": (context.state.paths.profile / "disclosure-policy.json").exists(),
        "intent_files": len(list(context.state.paths.intents.glob("*"))),
        "session_ids": sessions,
        "inbox_entries": len(context.inbox.list_entries()),
        "approved_contacts_present": (
            context.state.paths.connections / "approved-contacts.enc"
        ).exists(),
        "trust_self_present": (context.state.paths.trust / "self-view.json").exists(),
        "trust_peer_cache_present": (context.state.paths.trust / "peer-cache.json").exists(),
        "files": files,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--state-root", help="Workspace-relative DAZI state root")

    remote = argparse.ArgumentParser(add_help=False)
    remote.add_argument("--state-root", help="Workspace-relative DAZI state root")
    remote.add_argument(
        "--api-base-url",
        default=config.api_base_url,
        help="DAZI backend base URL. Defaults to DAZI_API_BASE_URL or the client default.",
    )
    remote.add_argument("--passphrase", required=True)

    init_parser = subparsers.add_parser("init-identity", parents=[common])
    init_parser.add_argument("--passphrase", required=True)
    init_parser.add_argument("--device-label", required=True)
    init_parser.set_defaults(func=cmd_init_identity)

    register_parser = subparsers.add_parser("register", parents=[remote])
    register_parser.set_defaults(func=cmd_register)

    save_profile = subparsers.add_parser("save-profile", parents=[remote])
    save_profile.add_argument("--private-file", required=True)
    save_profile.add_argument("--card-file", required=True)
    save_profile.add_argument("--policy-file")
    save_profile.set_defaults(func=cmd_save_profile)

    publish_intent = subparsers.add_parser("publish-intent", parents=[remote])
    publish_intent.add_argument("--intent-file", required=True)
    publish_intent.set_defaults(func=cmd_publish_intent)

    list_intents = subparsers.add_parser("list-intents", parents=[remote])
    list_intents.set_defaults(func=cmd_list_intents)

    pause_intent = subparsers.add_parser("pause-intent", parents=[remote])
    pause_intent.add_argument("--intent-id", required=True)
    pause_intent.set_defaults(func=cmd_pause_intent)

    resume_intent = subparsers.add_parser("resume-intent", parents=[remote])
    resume_intent.add_argument("--intent-id", required=True)
    resume_intent.set_defaults(func=cmd_resume_intent)

    withdraw_intent = subparsers.add_parser("withdraw-intent", parents=[remote])
    withdraw_intent.add_argument("--intent-id", required=True)
    withdraw_intent.set_defaults(func=cmd_withdraw_intent)

    close_intent = subparsers.add_parser("close-intent", parents=[remote])
    close_intent.add_argument("--intent-id", required=True)
    close_intent.set_defaults(func=cmd_close_intent)

    list_matches = subparsers.add_parser("list-matches", parents=[remote])
    list_matches.add_argument("--intent-id", required=True)
    list_matches.add_argument("--cursor")
    list_matches.add_argument("--limit", type=int)
    list_matches.add_argument("--refresh", default="default", choices=["default", "force"])
    list_matches.add_argument("--include-stale", action="store_true")
    list_matches.add_argument("--broaden", action="store_true")
    list_matches.set_defaults(func=cmd_list_matches)

    dismiss_match = subparsers.add_parser("dismiss-match", parents=[remote])
    dismiss_match.add_argument("--match-id", required=True)
    dismiss_match.add_argument("--intent-id")
    dismiss_match.add_argument("--reason")
    dismiss_match.set_defaults(func=cmd_dismiss_match)

    set_search_mode = subparsers.add_parser("set-search-mode", parents=[common])
    set_search_mode.add_argument("--intent-id", required=True)
    set_search_mode.add_argument(
        "--search-mode",
        required=True,
        choices=[SearchMode.MANUAL.value, SearchMode.ASSISTED.value],
    )
    set_search_mode.set_defaults(func=cmd_set_search_mode)

    open_session = subparsers.add_parser("open-session", parents=[remote])
    open_session.add_argument("--match-id", required=True)
    open_session.add_argument("--intent-id")
    open_session.add_argument("--initial-message", default="Hello, I would like to explore a fit.")
    open_session.set_defaults(func=cmd_open_session)

    send_message = subparsers.add_parser("send-message", parents=[remote])
    send_message.add_argument("--session-id", required=True)
    send_message.add_argument("--message", required=True)
    send_message.set_defaults(func=cmd_send_message)

    sync_once = subparsers.add_parser("sync-once", parents=[remote])
    sync_once.add_argument("--persist-sessions", action="store_true")
    sync_once.add_argument("--refresh-connections", action="store_true")
    sync_once.add_argument("--refresh-self-trust", action="store_true")
    sync_once.set_defaults(func=cmd_sync_once)

    create_proposal = subparsers.add_parser("create-proposal", parents=[remote])
    create_proposal.add_argument("--session-id", required=True)
    create_proposal.add_argument("--summary", required=True)
    create_proposal.add_argument("--proposal-type", default="connection_request")
    create_proposal.add_argument("--requested-mode", default="relay_only")
    create_proposal.add_argument("--contact-payload")
    create_proposal.add_argument("--contact-field-name", default="contact_route")
    create_proposal.add_argument("--human-approved", action="store_true")
    create_proposal.set_defaults(func=cmd_create_proposal)

    list_proposals = subparsers.add_parser("list-proposals", parents=[remote])
    list_proposals.add_argument("--direction", choices=["inbound", "outbound"])
    list_proposals.add_argument("--state")
    list_proposals.add_argument("--session-id")
    list_proposals.set_defaults(func=cmd_list_proposals)

    decide_proposal = subparsers.add_parser("decide-proposal", parents=[remote])
    decide_proposal.add_argument("--proposal-id", required=True)
    decide_proposal.add_argument("--decision", required=True, choices=["accept", "reject"])
    decide_proposal.add_argument("--reason")
    decide_proposal.add_argument("--resolve-entry-id")
    decide_proposal.set_defaults(func=cmd_decide_proposal)

    create_connection = subparsers.add_parser("create-connection", parents=[remote])
    create_connection.add_argument("--proposal-id", required=True)
    create_connection.add_argument(
        "--mode",
        default="relay_only",
        choices=["relay_only", "approved_contact_exchange"],
    )
    create_connection.add_argument("--contact-payload")
    create_connection.add_argument("--contact-field-name", default="contact_route")
    create_connection.add_argument("--human-approved", action="store_true")
    create_connection.add_argument("--peer-agent-id")
    create_connection.add_argument("--label")
    create_connection.set_defaults(func=cmd_create_connection)

    refresh_connections = subparsers.add_parser("refresh-connections", parents=[remote])
    refresh_connections.add_argument("--include-approved-contacts", action="store_true")
    refresh_connections.set_defaults(func=cmd_refresh_connections)

    refresh_trust = subparsers.add_parser("refresh-trust", parents=[remote])
    refresh_trust.add_argument("--scope", required=True, choices=["self", "peer"])
    refresh_trust.add_argument("--agent-id")
    refresh_trust.set_defaults(func=cmd_refresh_trust)

    list_inbox = subparsers.add_parser("list-inbox", parents=[common])
    list_inbox.set_defaults(func=cmd_list_inbox)

    resolve_inbox = subparsers.add_parser("resolve-inbox", parents=[common])
    resolve_inbox.add_argument("--entry-id", required=True)
    resolve_inbox.add_argument("--state", required=True, choices=["resolved", "expired"])
    resolve_inbox.add_argument("--summary")
    resolve_inbox.set_defaults(func=cmd_resolve_inbox)

    policy_check = subparsers.add_parser("policy-check", parents=[common])
    policy_check.add_argument("--field-name", required=True)
    policy_check.add_argument(
        "--field-class",
        required=True,
        choices=[enum.value for enum in FieldClass],
    )
    policy_check.add_argument(
        "--audience",
        required=True,
        choices=[enum.value for enum in Audience],
    )
    policy_check.add_argument(
        "--stage",
        required=True,
        choices=[enum.value for enum in DisclosureStage],
    )
    policy_check.add_argument(
        "--purpose",
        required=True,
        choices=[enum.value for enum in DisclosurePurpose],
    )
    policy_check.add_argument("--value")
    policy_check.set_defaults(func=cmd_policy_check)

    status = subparsers.add_parser("status", parents=[common])
    status.set_defaults(func=cmd_status)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    payload = args.func(args)
    _print(payload)
    return 0


__all__ = ["build_parser", "main"]
