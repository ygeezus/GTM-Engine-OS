---
name: enrichment-pipeline
description: "Enrich a CSV of companies or contacts through a provider waterfall while keeping raw data, cost and provenance. Use for: enrich this list, find emails for these leads, add firmographics."
---
# Enrichment Pipeline

## Process
1. **Profile the input.** Row count, usable keys (domain, LinkedIn URL, name) and duplicates.
2. **Check what you already have.** Look in the CRM and cache before you pay for a lookup.
3. **Order providers** by cost per usable result, not list price. See `knowledge/enrichment-waterfall.md`.
4. **Run 10 rows.** Check that names are names, domains match and titles are current.
5. **Run the batch** from a script with a checkpoint, a rate limit and a spend cap in code.
6. **Verify** emails with `/email-verify`. Keep deliverable rows only.
7. **Merge** back to the original. Keep every original column and the original row count.

## Rules
- Archive each raw response before you parse it. A dropped field costs a second lookup.
- Record `source`, `fetched_at` and `cost` for every enriched field.
- Confirm the current employer against the work-email domain. Profile data can show a job that ended years ago.
- Do not cache a failed lookup as an answer. Retry it.
- Never load a full dataset into a model's context. Process it in code.

## Report
Rows in, rows out, find rate by provider, verified rate, cost per verified contact, failures.
