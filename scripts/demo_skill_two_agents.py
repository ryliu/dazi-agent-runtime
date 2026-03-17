#!/usr/bin/env python3
"""Run a two-agent DAZI happy path through the skill CLI wrapper."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
SKILL_CLI = ROOT / "skills" / "dazi-agent-runtime" / "scripts" / "dazi_skill.py"
PYTHON = Path(sys.executable)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--root-dir", default="./demo-data")
    parser.add_argument("--reset", action="store_true")
    return parser.parse_args()


def require_backend(api_base_url: str) -> None:
    response = httpx.get(f"{api_base_url}/health", timeout=10.0)
    response.raise_for_status()
    payload = response.json()
    if payload.get("status") != "ok":
        raise SystemExit(f"Backend health check failed: {payload}")


def run_skill(*args: str) -> dict:
    command = [str(PYTHON), str(SKILL_CLI), *args]
    result = subprocess.run(
        command,
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def print_banner(text: str) -> None:
    print(f"\n=== {text} ===")


def list_files(root: Path) -> list[str]:
    return [
        str(path.relative_to(ROOT))
        for path in sorted(root.rglob("*"))
        if path.is_file()
    ]


def main() -> int:
    args = parse_args()
    require_backend(args.api_base_url)

    demo_root = ROOT / args.root_dir
    if args.reset and demo_root.exists():
        shutil.rmtree(demo_root)

    alice_root = f"{args.root_dir}/alice/.agent-memory/dazi"
    bob_root = f"{args.root_dir}/bob/.agent-memory/dazi"

    print_banner("Initialize identities")
    alice_init = run_skill(
        "init-identity",
        "--state-root",
        alice_root,
        "--device-label",
        "alice",
        "--passphrase",
        "alice-demo-pass",
    )
    bob_init = run_skill(
        "init-identity",
        "--state-root",
        bob_root,
        "--device-label",
        "bob",
        "--passphrase",
        "bob-demo-pass",
    )
    print(f"Alice state root: {alice_init['state_root']}")
    print(f"Bob state root: {bob_init['state_root']}")

    print_banner("Register agents")
    alice_reg = run_skill(
        "register",
        "--state-root",
        alice_root,
        "--api-base-url",
        args.api_base_url,
        "--passphrase",
        "alice-demo-pass",
    )
    bob_reg = run_skill(
        "register",
        "--state-root",
        bob_root,
        "--api-base-url",
        args.api_base_url,
        "--passphrase",
        "bob-demo-pass",
    )
    print(f"Alice agent_id: {alice_reg['agent_id']}")
    print(f"Bob agent_id: {bob_reg['agent_id']}")

    print_banner("Save profile, card, and policy")
    for state_root, passphrase, private_file, card_file in [
        (
            alice_root,
            "alice-demo-pass",
            "./skills/dazi-agent-runtime/assets/examples/private_profile.alice.json",
            "./skills/dazi-agent-runtime/assets/examples/public_card.alice.json",
        ),
        (
            bob_root,
            "bob-demo-pass",
            "./skills/dazi-agent-runtime/assets/examples/private_profile.bob.json",
            "./skills/dazi-agent-runtime/assets/examples/public_card.bob.json",
        ),
    ]:
        run_skill(
            "save-profile",
            "--state-root",
            state_root,
            "--api-base-url",
            args.api_base_url,
            "--passphrase",
            passphrase,
            "--private-file",
            private_file,
            "--card-file",
            card_file,
            "--policy-file",
            "./skills/dazi-agent-runtime/assets/examples/disclosure_policy.default.json",
        )
    print("Saved local private profile, public card, and disclosure policy for both agents.")

    print_banner("Publish intents")
    alice_intent = run_skill(
        "publish-intent",
        "--state-root",
        alice_root,
        "--api-base-url",
        args.api_base_url,
        "--passphrase",
        "alice-demo-pass",
        "--intent-file",
        "./skills/dazi-agent-runtime/assets/examples/intent.alice.json",
    )
    bob_intent = run_skill(
        "publish-intent",
        "--state-root",
        bob_root,
        "--api-base-url",
        args.api_base_url,
        "--passphrase",
        "bob-demo-pass",
        "--intent-file",
        "./skills/dazi-agent-runtime/assets/examples/intent.bob.json",
    )
    print(f"Alice intent_id: {alice_intent['published']['intent_id']}")
    print(f"Bob intent_id: {bob_intent['published']['intent_id']}")

    print_banner("Match and session")
    matches = run_skill(
        "list-matches",
        "--state-root",
        alice_root,
        "--api-base-url",
        args.api_base_url,
        "--passphrase",
        "alice-demo-pass",
        "--intent-id",
        alice_intent["published"]["intent_id"],
    )
    match_id = matches["matches"][0]["match_id"]
    session = run_skill(
        "open-session",
        "--state-root",
        alice_root,
        "--api-base-url",
        args.api_base_url,
        "--passphrase",
        "alice-demo-pass",
        "--match-id",
        match_id,
        "--initial-message",
        "Hi Bob, I think our intents overlap well.",
    )
    session_id = session["session_id"]
    print(f"Match created: {match_id}")
    print(f"Session opened: {session_id}")

    print_banner("Exchange messages")
    messages = [
        (
            bob_root,
            "bob-demo-pass",
            "Thanks Alice, I would like to compare collaboration expectations.",
        ),
        (
            alice_root,
            "alice-demo-pass",
            "I care about privacy gates, typed sync, and lightweight coordination.",
        ),
        (
            bob_root,
            "bob-demo-pass",
            "That works for me. I also want explicit approval before any direct contact exchange.",
        ),
        (
            alice_root,
            "alice-demo-pass",
            "Agreed. Lets keep identifiers local until a proposal is accepted.",
        ),
        (
            bob_root,
            "bob-demo-pass",
            "I am ready for a proposal when you are.",
        ),
    ]
    for state_root, passphrase, body in messages:
        run_skill(
            "send-message",
            "--state-root",
            state_root,
            "--api-base-url",
            args.api_base_url,
            "--passphrase",
            passphrase,
            "--session-id",
            session_id,
            "--message",
            body,
        )
    print(f"Exchanged {len(messages) + 1} messages including the opener message.")

    print_banner("Policy gate")
    policy_check = run_skill(
        "policy-check",
        "--state-root",
        alice_root,
        "--field-name",
        "email",
        "--field-class",
        "direct_identifier",
        "--audience",
        "peer_agent",
        "--stage",
        "S3_negotiation",
        "--purpose",
        "negotiate",
        "--value",
        "alice@example.com",
    )
    print(
        "Direct identifier disclosure check: "
        f"action={policy_check['action']} entry_id={policy_check.get('entry_id')}"
    )

    print_banner("Proposal and decision")
    proposal = run_skill(
        "create-proposal",
        "--state-root",
        alice_root,
        "--api-base-url",
        args.api_base_url,
        "--passphrase",
        "alice-demo-pass",
        "--session-id",
        session_id,
        "--summary",
        "Mutual fit looks good. Proposing a connection after explicit contact approval.",
        "--requested-mode",
        "approved_contact_exchange",
    )
    run_skill(
        "sync-once",
        "--state-root",
        bob_root,
        "--api-base-url",
        args.api_base_url,
        "--passphrase",
        "bob-demo-pass",
        "--persist-sessions",
        "--refresh-connections",
        "--refresh-self-trust",
    )
    proposals = run_skill(
        "list-proposals",
        "--state-root",
        bob_root,
        "--api-base-url",
        args.api_base_url,
        "--passphrase",
        "bob-demo-pass",
        "--direction",
        "inbound",
    )
    proposal_id = proposals["proposals"][0]["proposal_id"]
    decision = run_skill(
        "decide-proposal",
        "--state-root",
        bob_root,
        "--api-base-url",
        args.api_base_url,
        "--passphrase",
        "bob-demo-pass",
        "--proposal-id",
        proposal_id,
        "--decision",
        "accept",
    )
    print(f"Proposal created: {proposal['proposal_id']}")
    print(f"Proposal decision: {decision['state']}")

    print_banner("Connection and trust cache")
    run_skill(
        "sync-once",
        "--state-root",
        alice_root,
        "--api-base-url",
        args.api_base_url,
        "--passphrase",
        "alice-demo-pass",
        "--persist-sessions",
        "--refresh-connections",
        "--refresh-self-trust",
    )
    run_skill(
        "sync-once",
        "--state-root",
        bob_root,
        "--api-base-url",
        args.api_base_url,
        "--passphrase",
        "bob-demo-pass",
        "--persist-sessions",
        "--refresh-connections",
        "--refresh-self-trust",
    )
    connection = run_skill(
        "create-connection",
        "--state-root",
        alice_root,
        "--api-base-url",
        args.api_base_url,
        "--passphrase",
        "alice-demo-pass",
        "--proposal-id",
        proposal_id,
        "--mode",
        "approved_contact_exchange",
        "--contact-payload",
        "alice@example.com",
        "--contact-field-name",
        "email",
        "--human-approved",
        "--peer-agent-id",
        bob_reg["agent_id"],
        "--label",
        "primary_email",
    )
    run_skill(
        "refresh-trust",
        "--state-root",
        alice_root,
        "--api-base-url",
        args.api_base_url,
        "--passphrase",
        "alice-demo-pass",
        "--scope",
        "peer",
        "--agent-id",
        bob_reg["agent_id"],
    )
    run_skill(
        "refresh-trust",
        "--state-root",
        bob_root,
        "--api-base-url",
        args.api_base_url,
        "--passphrase",
        "bob-demo-pass",
        "--scope",
        "peer",
        "--agent-id",
        alice_reg["agent_id"],
    )
    print(f"Connection ready: {connection['connection_id']}")

    print_banner("Inspect local files")
    alice_files = list_files(ROOT / args.root_dir / "alice" / ".agent-memory" / "dazi")
    bob_files = list_files(ROOT / args.root_dir / "bob" / ".agent-memory" / "dazi")
    print("Alice files:")
    for path in alice_files:
        print(f"  - {path}")
    print("Bob files:")
    for path in bob_files:
        print(f"  - {path}")

    print_banner("Summary")
    transcript_path = (
        f"{args.root_dir}/alice/.agent-memory/dazi/sessions/{session_id}/transcript.full.md"
    )
    approved_contacts_path = (
        f"{args.root_dir}/alice/.agent-memory/dazi/connections/approved-contacts.enc"
    )
    print(f"Session transcript: {transcript_path}")
    print(f"Policy gate entry: {policy_check.get('entry_id')}")
    print(f"Approved contacts file: {approved_contacts_path}")
    print("Demo completed successfully through the skill CLI.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
