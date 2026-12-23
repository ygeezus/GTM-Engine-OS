---
name: hubspot-operations
description: "Change or integrate HubSpot safely: properties, workflows, custom objects, permissions, the API and data quality. Use for: HubSpot workflow, HubSpot API, custom object, CRM sync, lifecycle stage, CRM field looks wrong."
---
# HubSpot Operations

## Before a change
1. **Find every writer** of the field: native workflows, integrations, imports, people and scripts. Property history shows the source.
2. Write down the owner, purpose, trigger and rollback.
3. Export current values.
4. Test in a sandbox, then on 10 live records, then in full.
5. Update the system's page in the docs. An undocumented change is not finished.

## Data model choices
| Need | Use |
|---|---|
| One value that describes a record | Property |
| Many records per company, each with its own life | Custom object (check that your plan includes it) |
| An event at a point in time | Activity or event, with the real timestamp |
| A number you can work out | Calculated or rollup property, not a second copy |

Keep **contact status**, **lead stage**, **lifecycle stage** and **deal stage** separate. Write down which one drives the others.

## Integration traps
- **A 200 is not proof.** An archived owner ID can be accepted and echoed back, leaving a record with no active owner. Read back the business result.
- **Native automation races yours.** Do not assume your code made the stage change. Check the property history.
- **Order matters.** If a workflow copies contact fields to a new lead, set the contact fields first.
- **Email is a weak key.** People reply from aliases, and colleagues reply for each other. Match on more than the sender address.
- **Search is not instant.** New records take a moment to appear. Read by ID after a write.
- **Search is limited.** Check the current limits in the [search docs](https://developers.hubspot.com/docs/api-reference/search/guide). Use batch reads when you have IDs.
- **Webhooks repeat and arrive out of order.** Use an idempotency key and compare timestamps.

## Write rules for automation
1. Fill empty fields. Do not overwrite a person's value.
2. Never move a stage backwards.
3. Automation records facts. People set Qualified and Disqualified.
4. Support a dry run that prints every planned write.
5. Log record ID, field, old value, new value, reason and run ID.

## After a change
Run `/crm-outcome-audit`. Compare counts with the export.
