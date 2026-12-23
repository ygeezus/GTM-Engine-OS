---
name: linkedin-email-recovery
description: "Recover missing or undeliverable work emails by resolving the right LinkedIn profile first, then looking up and verifying. Use for: missing emails, recover undeliverable leads, find the LinkedIn URL for these people."
---
# Email Recovery Through LinkedIn

Name-and-domain lookups miss people with nicknames, new jobs or unusual domains. A confirmed profile URL is a stronger key.

## Process
1. Take rows with no email or a failed verification. Keep the reason.
2. Search the web for `site:linkedin.com/in "<name>" "<company>"`.
3. **Match in code:** surname present, first name or known nickname present, company in the title or snippet. Send uncertain rows to review.
4. Look up the work email from the profile URL.
5. Check that the email domain belongs to the company, then run `/email-verify`.
6. Merge the recovered rows and report recovered, still missing and mismatched.

## Rules
- A same-name profile at another company is a mismatch, not a job change. Prove the change first.
- Try 25 rows and estimate the cost per recovered email before the full run.
- Do not guess email patterns for people you could not identify.
