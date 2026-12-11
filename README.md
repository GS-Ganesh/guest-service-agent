# Guest Service Agent

An AI agent that monitors guest conversations for a multi-property short-term rental operation, **drafts replies for a human team to approve**, and routes operational requests (cleaning, luggage, vehicle registration, tracking cards) to the right place.

> **Status:** working prototype under active iteration. Design targets in this repo are labelled as estimates, not measured production results.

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

```
 Guest message
      |
      v
 PMS (property mgmt system) --webhook--> Make scenario --> Webhook Queue (sheet)
      |                                                        |
      | (fallback: poll inbox)                                 v
      +---------------------------------------------->  MAIN MONITOR (scheduled agent)
                                                         0. dedup guard
                                                         0.5 read queue (fast lane)
                                                         1. fetch only flagged conversations
                                                         2. classify -> draft | escalate | route
                                                         3. post card to team chat
                                                         4. log to Main DB sheet
                                                                |
                                         +----------------------+----------------------+
                                         v                      v                      v
                                  Cleaning/Luggage        Vehicle reg.           Tracking-card
                                  child monitor           child monitor          child monitor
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
