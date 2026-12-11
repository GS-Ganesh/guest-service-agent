# Architecture

## Components

| Component | Role |
|---|---|
| Main monitor | Scheduled agent. Finds new guest messages, classifies, drafts or escalates, posts a card, logs the outcome |
| Child monitors | Smaller scheduled agents that read only the sheet (never the PMS) and act on `PENDING` rows |
| Main DB sheet | Single source of truth for run history, conversation state and draft log |
| Queue tabs | `Webhook Queue`, `Cleaning Tasks`, `Luggage Requests`, `Vehicle Registration` |
| Make scenario | Receives PMS webhooks and appends them to the queue |
| Team chat space | Where drafts and escalations are posted for humans |

## Main monitor flow

```
Step 0    Dedup guard      last run < N min ago?  -> stop
Step 0.5  Fast lane        read PENDING rows from Webhook Queue
                           fetch only those conversations by ID
Step 1    Poll fallback    list inbox (limit, newest first) for anything not in the queue
Step 2    Compare          conversation updated-at vs. stored value; unchanged -> skip
Step 3    Classify         draft | escalate | route | ignore (courtesy closer, internal test)
Step 4    Host-reply check if a human already replied -> mark DONE, post nothing
Step 5    Output           post a card to the team chat, one per conversation
Step 6    Log              append to Main DB; the DB is the only record of the run
```

Budgets are explicit: a maximum number of API calls and a cap on cards posted per run, so one busy hour cannot blow up cost.

## Child monitor contract

Child monitors do not talk to the PMS. The main monitor writes a row; the child reads it.

```
main monitor --writes--> [Cleaning Tasks] status=PENDING
child monitor --reads PENDING--> checks whether team already handled it
                                 -> if yes: mark DONE silently
                                 -> if no : notify team, mark POSTED/DONE
```

Benefits: the PMS is only called from one place, failures are isolated, and each monitor's instructions stay short.

## State machine for queue rows

```
PENDING -> IN_PROGRESS -> DONE
                      \-> OUT_OF_SCOPE
```

## Classification buckets

1. Routine question with a known answer -> draft
2. Request needing a decision (early check-in, late checkout) -> conditional draft + team-only note
3. Operational request (cleaning, luggage, parking) -> route to queue + short confirmation draft
4. High-risk (damage, refund, lockout, safety, cancellation, distress) -> escalate, no draft
5. Courtesy closers and internal test traffic -> ignore, log

## Failure handling

- API lookup fails -> fall back to a holding reply, annotate the card, never block the run
- Duplicate webhook delivery -> post-ID dedup before any action
- Run overlap -> dedup guard on the last-run timestamp
- Missing permission or channel type -> detect, log, escalate; do not retry blindly
