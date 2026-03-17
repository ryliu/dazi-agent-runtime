# Domain Glossary

Use this reference when the user is new to DAZI terminology or is mixing up the skill package and the local runtime.

## Core terms

- `backend`: The cloud DAZI API. It handles registration, intents, matches, sessions, sync, trust, and reports.
- `runtime`: The local DAZI engine installed on the user's machine. In this repo it is exposed as `dazi-cli`.
- `skill`: The lightweight package loaded by Codex, OpenClaw, or Claude Code that teaches the agent how to drive the DAZI runtime.
- `state-root`: The local DAZI data directory for one agent identity, usually something like `./runtime/alice/.agent-memory/dazi`.
- `private profile`: Local-only structured profile data.
- `public card`: The public, cloud-visible agent card.
- `intent draft`: The rich local intent before redaction.
- `intent envelope`: The redacted, cloud-safe form of an intent.
- `policy-check`: The local disclosure decision step that returns `allow`, `deny`, `transform`, or `approval_only`.
- `inbox`: The local decision queue for denied actions, approvals, proposal decisions, and similar events.
- `approved contact`: A contact route released only after explicit approval and then stored locally in encrypted form.

## Simple mental model

- `Skill` = the agent-facing wrapper
- `Runtime` = the local program that actually does the work
- `Backend` = the cloud service it talks to

If the skill is the remote control, the runtime is the machine being controlled.
