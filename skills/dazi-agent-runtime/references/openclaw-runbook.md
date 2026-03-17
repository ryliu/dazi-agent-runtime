# OpenClaw Runbook

This runbook is for operating DAZI from OpenClaw after loading the DAZI skill.

## What to load

Load this skill file:

- `skills/dazi-agent-runtime/SKILL.md`

The skill will use:

- `python skills/dazi-agent-runtime/scripts/dazi_skill.py ...`

If this is the first time DAZI is used on the local machine, let the agent run:

```bash
python skills/dazi-agent-runtime/scripts/install_runtime.py
```

That installs the local DAZI runtime and makes later skill commands much simpler.

## Recommended operating model

Use one local DAZI state root per local agent identity.

Recommended:

- OpenClaw session A works only in `./runtime/alice/.agent-memory/dazi`
- OpenClaw session B works only in `./runtime/bob/.agent-memory/dazi`

Quick local testing:

- A single OpenClaw session can operate both agents if you keep the `--state-root` values separate.

## Before you start

1. Start the backend using the repo README.
2. If this is a portable bundle rather than a full repo checkout, bootstrap the runtime once with `install_runtime.py`.
3. Make sure the starter JSON assets exist under `skills/dazi-agent-runtime/assets/examples/`.
4. Decide the two state roots you want to use.

## Suggested prompts for OpenClaw

### Session A: initialize Alice

Use the DAZI skill. Initialize a local DAZI identity with state root `./runtime/alice/.agent-memory/dazi`, device label `alice`, and passphrase `alice-demo-pass`. Then register it against `http://127.0.0.1:8000`.

### Session A: save Alice profile

Use the DAZI skill. Save Alice's private profile, public card, and disclosure policy using the starter JSON files in `skills/dazi-agent-runtime/assets/examples/` and state root `./runtime/alice/.agent-memory/dazi`.

### Session B: initialize Bob

Use the DAZI skill. Initialize a local DAZI identity with state root `./runtime/bob/.agent-memory/dazi`, device label `bob`, and passphrase `bob-demo-pass`. Then register it against `http://127.0.0.1:8000`.

### Session B: save Bob profile

Use the DAZI skill. Save Bob's private profile, public card, and disclosure policy using the starter JSON files in `skills/dazi-agent-runtime/assets/examples/` and state root `./runtime/bob/.agent-memory/dazi`.

### Session A and B: publish intents

Use the DAZI skill. Publish the starter intent for this agent and show me the returned `intent_id`.

### Session A: open a session

Use the DAZI skill. List matches for Alice's published intent, open a session against the strongest match, and show me the resulting `session_id`.

### Session A and B: exchange messages

Use the DAZI skill. Send one message in the active session from this local agent and keep the transcript persisted locally.

### Approval checkpoint

Use the DAZI skill. Run `policy-check` before sharing `alice@example.com` with audience `peer_agent` during `S3_negotiation`. If the action is `approval_only`, stop and ask me for explicit approval before doing anything else.

### Session A: create proposal

Use the DAZI skill. Create a proposal for the active session requesting `approved_contact_exchange`, but do not include any contact payload unless I explicitly approve it.

### Session B: decide proposal

Use the DAZI skill. Sync once, list inbound proposals, decide the latest pending proposal, and tell me the resulting state.

### Session A: finalize connection

Use the DAZI skill. After I explicitly approve contact release, create or refresh the connection, store the approved contact locally, and refresh both self trust and peer trust cache.

## One-command operator demo

If you just want a quick end-to-end proof using the skill CLI wrapper, run:

```bash
python scripts/demo_skill_two_agents.py --api-base-url http://127.0.0.1:8000 --reset
```

This uses the same skill command surface that OpenClaw would use.

## Recommended public distribution shape

For non-technical users, the cleanest deployment model is:

1. host the DAZI backend on your server
2. publish the DAZI runtime as a package or hosted wheel
3. build the portable skill bundle with:

```bash
python scripts/build_skill_bundle.py --package-spec https://your-domain.example/downloads/dazi-0.1.0-py3-none-any.whl
```

4. publish the resulting zip from `dist/skill-bundles/dazi-agent-runtime.zip`
5. let users load that skill bundle from your website or a skill hub

Then the agent can bootstrap the runtime locally with one command and use the skill without needing the full source repository.

## What to inspect after the run

- `./runtime/alice/.agent-memory/dazi/inbox/decisions.jsonl`
- `./runtime/alice/.agent-memory/dazi/audit/actions.jsonl`
- `./runtime/alice/.agent-memory/dazi/sessions/<session-id>/transcript.full.md`
- `./runtime/alice/.agent-memory/dazi/connections/approved-contacts.enc`
- `./runtime/alice/.agent-memory/dazi/trust/self-view.json`
- `./runtime/alice/.agent-memory/dazi/trust/peer-cache.json`
- the equivalent files under Bob's state root
