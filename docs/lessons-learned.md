# Lessons learned

1. **Treat the agent like a new staff member with a handbook.** Splitting one huge prompt into a short core file plus step files made behaviour reviewable and diffable.
2. **Independent review catches rule drift.** I had separate reviewers compare rewritten instruction files against the originals to confirm no rule was lost or altered.
3. **A 403 tells you less than you think.** A rejection on a fake ID proves nothing about permissions. Test with a real but harmless object and an empty payload to distinguish permission, validation and routing errors.
4. **Cost scales with frequency x context.** Measure before tuning.
5. **Humans need a good approval surface.** Cards with the draft, a team-only note and the reason for escalation matter more than clever drafting.
6. **Plan for vendor deprecations early.** Mapping which fields and events a flow depends on made the migration risk visible months ahead.
7. **Keep a cap on every loop.** Per-run budgets for API calls and posted cards keep a bad hour from becoming a bad bill.
8. **Write down what you can't prove.** Estimates are labelled as estimates.
