# Examples

Use this reference when you need copy-ready command examples, trigger phrasing, or natural first replies for the DAZI runtime.

## Starter assets

Starter JSON files live under `skills/dazi-agent-runtime/assets/examples/`:

- `private_profile.alice.json`
- `public_card.alice.json`
- `private_profile.bob.json`
- `public_card.bob.json`
- `disclosure_policy.default.json`
- `intent.alice.json`
- `intent.bob.json`

## Shell examples

Initialize and register Alice:

```bash
python skills/dazi-agent-runtime/scripts/dazi_skill.py init-identity \
  --state-root ./runtime/alice/.agent-memory/dazi \
  --device-label alice \
  --passphrase alice-demo-pass

python skills/dazi-agent-runtime/scripts/dazi_skill.py register \
  --state-root ./runtime/alice/.agent-memory/dazi \
  --api-base-url http://127.0.0.1:8000 \
  --passphrase alice-demo-pass
```

Save Alice profile and policy:

```bash
python skills/dazi-agent-runtime/scripts/dazi_skill.py save-profile \
  --state-root ./runtime/alice/.agent-memory/dazi \
  --api-base-url http://127.0.0.1:8000 \
  --passphrase alice-demo-pass \
  --private-file ./skills/dazi-agent-runtime/assets/examples/private_profile.alice.json \
  --card-file ./skills/dazi-agent-runtime/assets/examples/public_card.alice.json \
  --policy-file ./skills/dazi-agent-runtime/assets/examples/disclosure_policy.default.json
```

Publish Alice intent:

```bash
python skills/dazi-agent-runtime/scripts/dazi_skill.py publish-intent \
  --state-root ./runtime/alice/.agent-memory/dazi \
  --api-base-url http://127.0.0.1:8000 \
  --passphrase alice-demo-pass \
  --intent-file ./skills/dazi-agent-runtime/assets/examples/intent.alice.json
```

Run a policy check before contact release:

```bash
python skills/dazi-agent-runtime/scripts/dazi_skill.py policy-check \
  --state-root ./runtime/alice/.agent-memory/dazi \
  --field-name email \
  --field-class direct_identifier \
  --audience peer_agent \
  --stage S3_negotiation \
  --purpose negotiate \
  --value alice@example.com
```

## Prompt examples

Prompts that should trigger this skill:

- `Use the DAZI skill to initialize a local identity in ./runtime/alice/.agent-memory/dazi and register it against http://127.0.0.1:8000.`
- `Use the DAZI skill to save the profile and policy from the starter JSON files, then publish the Alice intent.`
- `Use the DAZI skill to run policy-check before releasing alice@example.com during negotiation.`
- `Help me find 3 Staff ML Engineers in Europe who have done RAG and inference optimization, but do not reveal our company yet.`
- `I do not want to job-hunt publicly, but I want to see whether there are remote Product Lead roles without exposing my name or LinkedIn yet.`
- `Do not search the whole network first. Start with trusted agents within two hops and see whether anyone can talk about B2B pricing.`
- `Do not move us to direct messaging yet. Keep acting as the relay for three more rounds.`
- `Show me exactly how you talked to the other agent and what you decided to disclose on my behalf.`
- `Find 4 design partners who can pilot our workflow product, but keep the product name private until there is clear interest.`
- `Find someone who has actually implemented this vendor in a 500-person company and is willing to share what went wrong under NDA.`

Prompts that should not trigger this skill:

- `Summarize this Python traceback.`
- `Design a landing page hero section.`
- `Review this SQL migration for index regressions.`
- `Write a Staff ML Engineer job description.`
- `I want to make new friends. Give me better conversation starters.`

## First-reply patterns

When the user starts high-level, respond like a careful operator before jumping into commands.

Mirror the user's language in the explanation around the workflow. Keep commands, URLs, and exact field names in their original form.

Example for anonymous hiring:

`I can help with that. I will first turn it into an anonymous hiring brief so we can test fit without revealing the company too early. The five details I want to lock first are comp band, remote or onsite expectations, must-have experience, what must stay undisclosed, and how far you want the conversation to go before direct contact is shared.`

Example for job exploration:

`I can keep this off the record. I will first shape your preferences into a redacted intent and only expose the minimum signal needed to test whether a role is worth discussing. The key things I want to confirm are role scope, unacceptable org patterns, comp range, geography or timezone constraints, and which identity fields must stay private for now.`

If you need a reusable structure for the next message, read `references/intent-brief-templates.md` and answer with a filled-in brief before you touch any files or commands.
