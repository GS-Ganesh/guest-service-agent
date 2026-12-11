# Safety and guardrails

## 1. The agent never sends
Drafts are posted to an internal chat space. A person reviews, edits, and sends from the PMS inbox. Even if send-message access is later confirmed, enabling auto-send is a separate business decision requiring a test conversation first.

## 2. No promises in guest text
Draft rules forbid: fees or amounts, "complimentary" or waiver wording, confirming availability or approval, and repeating times the guest gave. Money and exceptions are human decisions.

## 3. Hard escalation list
Damage, refunds, discounts, cancellations, lockouts, cleanliness complaints, maintenance, lost items, safety, and anything unclear or distressed. These get a flagged card with context, not a draft.

## 4. Secrets handling
- API client ID/secret and tokens are never pasted into chat or logs
- Stored as encrypted files outside any synced/shared folder
- Access tokens are cached and reused (the API limits logins per day)

## 5. Read-only by default
Research and diagnostic runs are explicitly read-only. Tests that touch a write endpoint use an empty or invalid payload so a rejection is guaranteed and nothing can reach a guest.

## 6. Idempotency
Dedup guard on run time, per-post ID dedup on webhook events, and a "host already replied" check before drafting.

## 7. Least privilege
A dedicated service identity for the agent, separate from any person's account.
