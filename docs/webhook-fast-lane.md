# Webhook fast lane

## Idea
Instead of scanning every conversation on a timer, receive an event when a guest message arrives, queue it, and let the monitor fetch only that conversation.

## Flow
```
PMS event "message received"
   -> Make webhook
   -> filter: guest-authored messages only
   -> filter: ignore payloads older than a staleness window (e.g. 6h)
   -> append row to Webhook Queue (status = PENDING)

Main monitor, Step 0.5
   -> read PENDING rows
   -> for each: fetch the conversation by ID
   -> property/listing filtering happens here, not in Make
   -> host already replied? mark DONE, skip
   -> otherwise classify/draft as normal, mark DONE
```

## Design decisions
- **Filter in the agent, not in Make.** Keeps PMS credentials out of the automation platform. The inbox call the agent already makes returns the listing ID.
- **Make stays tiny:** two modules (trigger + sheet append), about 2 operations per guest message.
- **Staleness filter** avoids replaying old queued payloads when a scenario is re-enabled.
- **Idempotent:** status column plus post ID prevents double handling.

## Queue schema
See [../schemas/webhook_queue.csv](../schemas/webhook_queue.csv).

## Open questions I tracked
- Will the message-received event survive a planned API/webhook migration?
- Do events fire for every booking channel? How are attachment-only messages represented (empty body, no post ID)?
- Retry, duplicate and ordering semantics on delivery failure
- Can subscriptions be scoped to a subset of listings?

## Fallback
If the webhook is silent, the monitor still polls the inbox on a longer interval, so a broken webhook degrades cost, not coverage.
