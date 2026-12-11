# Main Monitor (generic spec)

Runs on a schedule. Covers all configured properties.
All identifiers below are placeholders.

```
DB_SHEET_ID     = <your-sheet-id>
TEAM_SPACE      = <chat-space-id>
MIN_GAP_MINUTES = 4
MAX_API_CALLS   = 5      # normal run
MAX_CARDS       = 3      # per run
```

## Step 0 - Dedup guard
Read the last row of `Main DB`. If its timestamp is less than `MIN_GAP_MINUTES` ago, stop.

## Step 0.5 - Webhook fast lane
Read `Webhook Queue` rows with `status = PENDING`. For each, fetch that conversation by ID. Skip the full inbox scan for these.

## Step 1 - Inbox poll (fallback)
List conversations, newest first, limit 100. Keep only configured properties.

## Step 2 - Change detection
Compare each conversation's `updatedAt` with the stored value. Unchanged -> skip.

## Step 3 - Host-reply check
If a human already replied after the guest's last message, mark DONE and post nothing.

## Step 4 - Classify
`draft` | `escalate` | `route` | `ignore`. Escalation list lives in `step-escalate.md`.

## Step 5 - Output
Post one card per conversation to `TEAM_SPACE`:

```
<emoji> <Guest first name> | <Unit> | <Channel>
Guest said: <short quote or summary>
Draft: <reply text>              (omitted for escalations)
Note: <team-only line>
```

Draft tone rules: plain, warm, no filler, no fees, no promises, no repeated details.

## Step 6 - Log
Append to `Main DB`: timestamp, conversation ID, outcome, card reference. The DB is the only record of the run.

## Never
- Send anything to a guest
- Read or write outside the configured sheet and chat space
- Exceed `MAX_API_CALLS` or `MAX_CARDS`
