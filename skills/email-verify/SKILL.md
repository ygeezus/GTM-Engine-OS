---
name: email-verify
description: "Verify an email list before sending and keep deliverable addresses only. Use for: verify these emails, check deliverability, clean this list before upload."
---
# Email Verify

## Process
1. Normalize to lowercase, trim and deduplicate. Remove role accounts and opt-outs.
2. Look up MX records. Set aside domains behind strict security gateways.
3. Send the rest to your verifier in batches, with a checkpoint file.
4. Keep `deliverable`. Put `catch_all`, `unknown` and `undeliverable` in separate files.
5. Retry `unknown` once, later. It is often a timeout.

## Rules
- Do not trust an `email_status` field from a data provider. Verify again.
- Stop on 401, 402 or 429 and report it. An exhausted account can look like a list of bad emails.
- If one mailbox provider shows far more failures than the rest, suspect the verifier first.
- Never print an API key.

## Report
Input, unique, removed by reason, deliverable count and rate, cost.
