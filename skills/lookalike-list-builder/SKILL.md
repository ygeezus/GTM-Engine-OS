---
name: lookalike-list-builder
description: "Expand from known-good customers to a ranked list of similar companies. Use for: find companies like X, build a lookalike list, expand from our best customers."
---
# Lookalike List Builder

## Process
1. **Choose seeds from closed-won accounts,** not logos you like. Use 5 to 10 per cluster. Two clusters must not share a seed, or you cannot attribute results.
2. **Write what the seeds share** and what you sell. Similarity without a product description returns companies that look alike but do not buy.
3. **Query a lookalike source.** Tools that match on website content usually beat industry tags. Pull about 200 per cluster.
4. **Score each result** with `/company-icp-classifier`. Keep the evidence and the reason.
5. **Cut** to the top band. About a third is a sensible first cut. Review 10 rows on each side of the line before you accept it.
6. **Suppress** customers, open opportunities, competitors and recent contacts.
7. **Find contacts,** then run `/email-verify`.

## Rules
- State the expected cost before a paid run. Test 10 rows first.
- Never output an unverified email.
- Keep removed rows in a `_removed.csv` with the reason.

## Output
`company_name, domain, seed_cluster, fit_score, fit_reason, contact_name, title, email, email_status`
plus counts at each stage: found, kept, contacts found, verified.
