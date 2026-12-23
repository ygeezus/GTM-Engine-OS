---
name: clay-operations
description: "Design Clay tables that stay cheap, traceable and maintainable: structure, waterfalls, AI columns, HTTP calls and CRM sync. Use for: Clay table, Clay waterfall, Clay credits, Claygent, Clay to HubSpot."
---
# Clay Operations

## Table design
1. One table per entity: companies, then people. Link them by domain.
2. Put columns in cost order: import, free checks, filters, paid enrichment, AI, export.
3. Add a `ready` formula. Paid columns run only when it is true.
4. Name columns by meaning and source, such as `headcount_provider`.

## Waterfalls
Cheapest reliable provider first. Stop when a value is found **and** valid. Record which provider answered. Review hit rate and cost each month.

## AI columns
- Give the evidence as input. Do not ask the model to remember.
- Ask for fixed values: `fit | not_fit | unclear`, plus a quote.
- Test 20 rows with known answers. Keep the prompt in version control.

## HTTP and webhooks
Handle 429, set a timeout and store the raw response. Keep keys in connections, never in a prompt or formula.

## CRM sync
Upsert on a stable key. Fill empty fields only. Write a `source` and `synced_at`. Follow `/hubspot-operations`.

## Before you press run
Turn off auto-update, run 10 rows, multiply the credits, then decide. Move the job to code when it needs version control, large volume or tests.
