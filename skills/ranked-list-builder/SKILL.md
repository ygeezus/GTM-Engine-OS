---
name: ranked-list-builder
description: "Build a verified lead list that arrives sorted best-fit-first, with a reason beside every account. Use for: build me a ranked list, find companies that fit and score them, who should we call first."
---
# Ranked List Builder

A database export tells you who exists. A ranked list tells you where to start.

## Process
1. **Load the scoring rules.** No written ICP means stop. A blank rubric gives a confident, wrong list.
2. **Source.** Free-text ICP: semantic search. Seed customers: `/lookalike-list-builder`. Exact filters: a company database. Merge on domain.
3. **Clean before you score.** Remove customers, competitors, dead websites and domains behind email security gateways.
4. **Score** with `/company-icp-classifier`. Each row gets a verdict, a score and one line of evidence.
5. **Add timing** with `/buying-window`.
6. **Find and verify contacts,** best accounts first. Leave a field blank rather than guess.
7. **Assign the motion** and sort by fit, then by timing.

## Rules
- Use a model with evidence for fit, not regex or vendor filters. Hand-check at least 30 rows and report the error rate.
- Never delete rows. Write `_removed.csv` with a reason.
- Deduplicate across every live campaign, not only this one.

## Output
```
company_name, domain, industry, headcount, icp_score, icp_tier, icp_reason,
buying_window_score, why_now, motion_tier, contact_name, title, email, email_status
```
Print a scorecard: sourced, removed by reason, scored by tier, verified contacts, top 10.
