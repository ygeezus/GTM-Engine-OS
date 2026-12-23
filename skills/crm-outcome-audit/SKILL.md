---
name: crm-outcome-audit
description: "Find silent CRM failures that API logs miss: records with archived owners, status and stage conflicts, unowned open leads, duplicates and stalled syncs. Read-only. Use for: audit the CRM, why are leads not worked, check the sync, CRM data quality."
---
# CRM Outcome Audit

An integration can return success while the business result is wrong. This audit checks the result.

```bash
# offline sample, no key
python3 skills/crm-outcome-audit/scripts/audit.py --snapshot skills/crm-outcome-audit/fixtures/snapshot.json --now 2026-01-15T12:00:00Z

# live HubSpot, read-only. Needs HUBSPOT_TOKEN with owner, contact and lead read scopes
python3 skills/crm-outcome-audit/scripts/audit.py --live --save-snapshot private/crm.json
```

| Check | Why it matters |
|---|---|
| `inactive_owner` | The API accepted an owner who no longer works the queue |
| `unowned_open_lead` | Nobody will follow up |
| `status_stage_conflict` | Two fields disagree, so reports and lists disagree |
| `duplicate_email` | Two reps may work one person |
| `stale_sync` | The newest synced activity is too old. The job may be dead while its health check is green |

Exit code: `0` clean, `1` findings, `2` could not run. Schedule it and alert on `1` **and** `2`.

The script never writes. Show findings to the owner before anyone changes records. A conflict tells you two fields differ, not which one is right.

**Status:** the checks are tested offline. Test `--live` in a sandbox portal before you rely on it.
