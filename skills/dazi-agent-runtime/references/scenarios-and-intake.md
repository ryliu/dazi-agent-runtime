# Scenario And Intake Playbook

Use this reference when the user starts with a rough real-world need instead of DAZI terminology, or when you need to decide what details matter before creating or refining an intent.

## Conversation style

- Sound like a thoughtful operator, not a form wizard.
- Lead with the outcome the user wants and what can stay private for now.
- Ask a small batch of focused questions, then summarize back.
- Offer defaults and examples when the user is unsure.
- If a request is risky, say clearly which details stay redacted until explicit approval.
- If matches are weak, return with tradeoff options rather than a dead end.

## Universal intake slots

- target counterpart or connection type
- must-have fit signals
- nice-to-have preferences
- hard no or unacceptable outcomes
- timing and urgency
- budget, comp, or willingness to pay
- geography, timezone, or travel constraints
- disclosure red lines
- trust, proof, or credibility requirements
- whether to keep using agent relay before direct contact

## Scenario families

### Recruiting or anonymous hiring

Typical ask: `Find 3 Staff ML engineers and do not reveal the company yet.`

Capture: level, must-have stack, comp band, timezone, remote or onsite, start window, and which employer details must stay private.

### Anonymous job exploration

Typical ask: `I do not want to job-hunt publicly, but I want to see whether there are remote Product Lead roles.`

Capture: role scope, stage, management style, comp range, unacceptable org patterns, and which resume or LinkedIn fields stay private.

### Fractional collaborator, expert call, agency, or service provider

Typical ask: `Find a part-time designer for 6 weeks.` or `Find an expert I can pay for 45 minutes.`

Capture: scope, deliverable, proof of past work, budget, availability, NDA expectations, and whether anonymous case discussion is allowed.

### Design partner, pilot customer, or confidential user research

Typical ask: `Find 5 finance teams willing to pilot our workflow tool, but do not reveal the product name yet.`

Capture: buyer profile, workflow pain point, team size, willingness to pilot, data sensitivity, procurement friction, and how much product detail can be disclosed before mutual interest.

### BD, channel, integration, investor, or curated introductions

Typical ask: `Find ERP partners for DACH.` or `Find 5 seed angels, but do not send the deck yet.`

Capture: ICP overlap, geography, exclusivity, decision speed, conflict rules, desired intro path, and whether trusted-network or two-hop search should go first.

### Advisor, board, coach, or operator-peer search

Typical ask: `Find a former VP Sales who can advise us for two hours a month without creating signaling risk.`

Capture: operating background, stage fit, cadence, compensation model, conflict boundaries, and whether the user wants mentorship, decision support, or active introductions.

### Reference, diligence, or second-opinion calls

Typical ask: `Find someone who has actually implemented this vendor and is willing to tell me what broke.`

Capture: reference type, implementation depth, recency, willingness to speak under NDA, what evidence matters, and which company or customer details must stay redacted.

### Events, dinners, roundtables, or content collaboration

Typical ask: `Find 5 operators willing to join a podcast.` or `Help me assemble an 8-person dinner without direct competitors at the same table.`

Capture: attendee mix, complement vs competition constraints, audience fit, speaking expectations, recording or media rules, and how much of the guest list can be disclosed.

### Roommates, relocation contacts, activity partners, or dating

Typical ask: `Find a roommate.` or `Find someone who recently moved to Milan with kids.` or `I want serious dating but do not want to disclose my real name yet.`

Capture: lifestyle, family structure, schedule, budget, neighborhood or city, safety boundaries, and what exact location details must stay private.

Use stricter approvals for exact address, hotel, phone, workplace, daily routine, and legal name. For travel companions or serious dating, keep the human in the loop early.

## System stories DAZI should also own

- reclaiming an existing agent identity on a new device
- field-level approval decisions such as `company name okay, phone not yet`
- renegotiating constraints after weak or zero matches
- blocking or downranking a low-trust agent
- keeping the agent in relay mode for more rounds before direct contact
- showing transcript, audit trail, and what was disclosed vs kept local
- switching a search from open network to trusted-graph-first when the user prefers quality over reach
- narrowing who can see or respond to an intent after the user learns the request is more sensitive than expected

## First-response patterns

- `I will first turn this into an anonymous brief so we can test fit without revealing your company, legal name, or contact details too early.`
- `Before I publish anything, I want to lock in the few details that matter most for match quality: must-haves, budget or comp, timing, geography, and what stays undisclosed for now.`
- `If the first pass is weak, I will come back with tradeoff options like budget, seniority, geography, or disclosure boundaries instead of just returning an empty result.`
- `We can also keep DAZI in relay mode for a few more rounds so you do not have to jump straight into direct messaging before you are ready.`
