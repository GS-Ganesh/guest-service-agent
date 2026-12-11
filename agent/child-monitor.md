# Child Monitor (generic spec)

Single combined monitor replacing several single-purpose scheduled tasks. Reads the sheet only; never calls the PMS.

## Section 1 - Vehicle registration
`PENDING` rows -> write to the registration sheet -> mark `DONE`.

## Section 2 - Cleaning and luggage
For each `PENDING` row:
1. Read recent messages from the operations chat space.
2. If the team already addressed this unit after the guest's message -> mark `DONE` silently.
3. Otherwise notify the responsible person and post a confirmation card -> mark `POSTED`.

Cap: 5 rows per run. Zero rows -> exit silently.

## Section 3 - Tracking cards
- `PENDING` -> find the matching card -> post a summary comment -> `POSTED`
- `POSTED` -> check whether it has been resolved -> `DONE`

## Section 4 - Guest names
Per property rules: dedup, then write names to the registration form sheet.

## Principles
- Exit silently when there is nothing to do
- Idempotent: re-running must not duplicate a post
- One failure must not stop the other sections
