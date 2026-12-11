# Guest Service Agent

[![tests](https://github.com/GS-Ganesh/guest-service-agent/actions/workflows/tests.yml/badge.svg)](https://github.com/GS-Ganesh/guest-service-agent/actions/workflows/tests.yml)

An AI agent that monitors guest conversations for a multi-property short-term rental operation, **drafts replies for a human team to approve**, and routes operational requests (cleaning, luggage, vehicle registration, tracking cards) to the right place.

> **What is in this repo:** the sanitized design and agent instructions, plus a small offline demo with fictional data. The demo was written for this repo and is not the production code. Numbers labelled as estimates are estimates, not measured results.

## Try it in one minute

Needs Python 3.9 or newer. No installs, keys or network access.

```bash
python demo/run_demo.py
python -m unittest discover -s tests -v
```

Sample output:

```
[ESCALATE] Guest B | Unit 2
  Guest said: The heater is not working and I want a refund.
  Team note: Needs a person. Reason: refund

[DRAFT] Guest A | Unit 1
  Guest said: Can we check in early today?
  Draft (a person sends this): We need that time to prepare the home between stays. ...
  Team note: Calendar: conflict
```

The demo swaps the LLM for a keyword classifier so each run gives the same result. The tests cover the rules that matter most: escalation always wins, duplicates post once, budgets hold, and no message is lost when a run stops early.

## Why this exists

Guest messages arrive across several booking channels at all hours. A small team has to read, classify and answer each one, and also relay requests to cleaners and log issues. The agent takes the repetitive first pass so people only review and decide.

## What it does

| Function | Behaviour |
|---|---|
| Guest messaging | Reads new guest messages, classifies them, drafts a reply in the team's tone, and posts the draft to a team chat space for approval |
| Escalation | Damage, refunds, lockouts, safety, unclear or distressed messages are flagged to a human with context instead of drafted |
| Early check-in / late checkout | Checks the reservation calendar for conflicts and drafts a conditional reply plus a team-only note |
| Cleaning and luggage | Writes structured requests to a queue, then a second monitor notifies the right team and confirms |
| Vehicle registration | Collects plate details from guests and logs them for the parking registration sheet |
| Task tracking | Posts a summary comment on the matching tracking card and follows it until resolved |

## Hard rule: the agent never sends

Every guest-facing reply is a **draft** that a person copies and sends. Nothing is auto-sent, even if the API permits it. See [docs/safety-and-guardrails.md](docs/safety-and-guardrails.md).

## Architecture at a glance

```mermaid
flowchart TD
    G[Guest message] --> P[Property management system]
    P -- webhook --> M[Make scenario]
    M --> Q[(Webhook queue)]
    Q -- fast lane --> A[Main monitor]
    P -. fallback poll .-> A
    A --> C{Classify}
    C -- routine --> D[Draft card]
    C -- high risk or unclear --> E[Escalation card]
    C -- cleaning, luggage, parking --> T[(Task queues)]
    T --> K[Child monitor]
    D --> H[Team chat: a person reviews and sends]
    E --> H
    K --> H
```

Details: [docs/architecture.md](docs/architecture.md)

## The interesting engineering problem: token cost

The first version polled every conversation on a short interval. Each run re-read full histories of any conversation that changed, so a single working session exhausted its usage limit in roughly two hours, and later messages were missed.

What I did about it:

1. **Immediate:** halved the schedule frequency (5 min to 10 min), which roughly halves consumption.
2. **Root-cause write-up:** [docs/token-optimization-rca.md](docs/token-optimization-rca.md)
3. **Structural fix:** an event-driven "webhook fast lane" so the agent only fetches a conversation when a new guest message actually arrived. See [docs/webhook-fast-lane.md](docs/webhook-fast-lane.md).

## Repo layout

```
docs/       architecture, safety model, token RCA, webhook fast lane, lessons learned
agent/      sanitized, generic versions of the agent instruction files
demo/       offline demo with fictional data
tests/      unit tests for the demo
schemas/    sheet/queue column definitions
make/       workflow design for the webhook-to-queue scenario
```

## Tech stack

- LLM agent runtime with scheduled tasks (Claude)
- Property-management system REST API (OAuth client credentials)
- Make.com for webhook intake
- Google Sheets as state/queue/log store
- Google Chat for team notifications and approvals
- Trello for tracking cards

## What I'd highlight

- Designing an agent around **human-in-the-loop** approval rather than autonomy
- **Idempotency and dedup** (dedup guard, per-post IDs, "has the host already replied?" check)
- Diagnosing and reducing **LLM token burn** in a scheduled-agent design
- Splitting one big agent into a **main monitor plus focused child monitors** with a shared sheet as the contract
- Handling **API rate limits, token reuse and deprecation planning**

## Notes on this repo

All names, IDs, spaces, sheets and credentials are placeholders. No real guest or business data is included.
