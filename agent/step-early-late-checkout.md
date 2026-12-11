# Step: early check-in / late checkout (generic)

Applies when a guest asks to arrive before standard check-in or leave after standard checkout.

## Rules
- Draft only. A person decides yes/no and any charge.
- No fees, waivers, "complimentary", or promises of availability.
- If the message also matches a hard-escalation item, escalate the whole message.

## Calendar check
Query reservations for the unit where another stay checks out (early check-in) or checks in (late checkout) on that date, excluding cancelled stays.

Team-only note, one line:
```
Calendar: no conflict
Calendar: conflict (<unit>: another guest checks out <date> <time>)
Calendar: not checked (lookup failed)
```

## Branches (early check-in)
| Condition | Draft intent |
|---|---|
| Conflict | Explain cleaning needs the time; say we will confirm here if it is ready earlier |
| No conflict, 2+ days out | Standard time applies; invite them to ask closer to arrival |
| No conflict, 0-1 days or lookup failed | Holding reply; team confirms |

If the lookup fails, use the holding reply and annotate the card. Never block the run.
