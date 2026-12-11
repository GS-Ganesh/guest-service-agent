# RCA: scheduled agent exhausts its usage limit

## Symptom
The main monitor ran on a short interval during the shift. After roughly two hours the session hit its usage limit and stopped; guest messages arriving afterwards went unanswered until the next login.

## Root cause
- Each run listed the whole inbox for every property
- Any conversation whose updated-at changed was re-fetched with full history (order of 10k tokens each)
- A scheduled session also carries accumulating context between runs
- Short interval multiplied the cost: runs per hour x conversations changed x history size

Rough model (estimates, not billing data):

```
tokens/run  ~ 30k-50k on a busy day
runs/hour   ~ 6-7 at a 9-minute interval, ~12 at a 5-minute interval
```

## Fixes, in order

| Step | Change | Expected effect |
|---|---|---|
| 1 | Lengthen the interval (5 -> 10 min) | About half the runs, about half the tokens |
| 2 | Single combined child monitor instead of several | Less duplicated startup/context cost |
| 3 | Dedup guard + per-run budgets | Caps worst-case spend |
| 4 | Webhook fast lane | Fetch only conversations with a new guest message; estimated 70-80% reduction |
| 5 | Evaluate alternatives (email trigger, page scraping) | Pick on token cost and reliability |

## Alternatives considered
- **Email notification trigger:** each new channel message produces a notification email that wakes the agent. Cheap, but latency between message and email is unknown.
- **Page scraping:** read the live inbox for unread indicators. Avoids API cost but is brittle.
- **Webhook to queue (chosen direction):** lowest latency, minimal tokens, needs a stable event contract.

## Lesson
For scheduled LLM agents, cost is `frequency x context`. Cut either by making the agent event-driven and fetching only what changed.
