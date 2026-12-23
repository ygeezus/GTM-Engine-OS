---
name: n8n-operations
description: "Build and run n8n workflows for GTM that survive real traffic: idempotency, error handling, versioning and liveness. Use for: n8n workflow, webhook automation, n8n stopped, queue mode, workflow not running."
---
# n8n Operations

## Standard shape
`webhook -> verify -> normalize -> already done? -> work -> write -> confirm -> mark done`

- **Normalize once.** Later nodes should not know the source's field names.
- **Deduplicate early,** before paid calls. Store the marker somewhere durable.
- **Confirm** the record in the destination before you mark it done.

## Traps
| Trap | Fix |
|---|---|
| A node that never errors hides a 401 | Check the status code and branch |
| An HTTP node replaces the item's data | Merge the original item back |
| Test and live behavior differ | Test with a saved real payload, then check a live run |
| Editing in the UI loses history | Export the JSON to Git after each change |
| Unpinned image upgrades itself | Pin one exact version for every service |
| Main service is up but the worker is dead | Watch the last **finished** run |
| The alert depends on n8n | Put the watchdog outside it. See `systems/n8n-watchdog/` |

## Before activation
Owner, error workflow, retry plan, credential list, dry-run flag, sample payload and rollback export.
