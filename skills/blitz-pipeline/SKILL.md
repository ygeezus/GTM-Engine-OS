---
name: blitz-pipeline
description: "Build a contact list end to end from a B2B data API: companies, decision makers, emails and verification. Written for Blitz, and the steps apply to any provider. Use for: build a list, find decision makers, company search to emails."
---
# Company-to-Contact Pipeline

## Process
1. **Count first.** Run the company query for a total. Adjust filters until the count is believable.
2. **Pull companies** with pagination and a checkpoint. If results hit a provider cap, split by location or size.
3. **Judge fit** with `/icp-score-leads`. Provider industry filters let many poor fits through.
4. **Find people** with a waterfall of titles from best to acceptable. Set the contact cap per account on purpose.
5. **Find emails** by profile URL.
6. **Confirm the employer** against the email domain.
7. **Verify** with `/email-verify`, clean names, deduplicate and suppress.

## Rules
- Check enum values against current docs. A wrong value can return zero rows with a 200.
- An empty 200 is a warning. Rerun with one filter removed.
- Respect the rate limit in code. Back off on 429.
- Save raw responses. Merge from the saved copy.
- For runs longer than an hour, use a hosted job with persistent storage.

## Funnel report
Companies found, fit, with contacts, contacts, emails, verified, uploaded. Explain each drop.
