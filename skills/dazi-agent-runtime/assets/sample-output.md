# Sample Output

These are abbreviated examples of what the DAZI runtime returns.

## `init-identity`

```json
{
  "status": "initialized",
  "agent_id": null,
  "state_root": "/workspace/runtime/alice/.agent-memory/dazi",
  "agent_file": "/workspace/runtime/alice/.agent-memory/dazi/identity/agent.json",
  "keystore_file": "/workspace/runtime/alice/.agent-memory/dazi/identity/keystore.enc",
  "recovery_file": "/workspace/runtime/alice/.agent-memory/dazi/identity/recovery/recovery-pack.enc"
}
```

## `policy-check`

```json
{
  "action": "approval_only",
  "field_name": "email",
  "field_class": "direct_identifier",
  "reason_code": "direct_identifier_requires_human_approval",
  "decision_inbox_entry_required": true,
  "entry_id": "6ad49c0a-0000-4000-8000-000000000000"
}
```

## `status`

```json
{
  "state_root": "/workspace/runtime/alice/.agent-memory/dazi",
  "identity_present": true,
  "private_profile_present": true,
  "public_card_present": true,
  "policy_present": true,
  "inbox_entries": 1,
  "approved_contacts_present": false
}
```
