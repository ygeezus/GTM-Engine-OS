# Silent failures

Patterns from running GTM automation in production. Details are generalized.

| What everyone saw | What was true | The check that catches it |
|---|---|---|
| CRM write returned 200 | The owner was archived, so nobody saw the lead | Join records to **active** owners |
| Workflow ran with no errors | A native workflow made the change first, so the "if I changed it" branch never ran | Compare booked meetings with alerts sent |
| Health check was green | The API key had been rotated and every real call failed | Make an authenticated call in the check |
| New runs kept appearing | The worker was dead and runs were only queued | Age of the last **finished** run |
| Sync finished | A bad bulk status was copied to good records | Dry run, diff review and "never move backwards" |
| Contact "missing" from the CRM | The person replied from an alias | Match on thread and company, not only sender |
| Enrichment found nothing | The provider account was out of credit | Treat 401, 402 and 429 as failures, not empty answers |

## Principles
1. **Reconcile.** Count at the source, count at the destination, explain the difference.
2. **Put the watcher outside.** A monitor inside a dead system is also dead.
3. **Unknown is not healthy.** No data should raise an alert.
4. **Find the cause before a restart.** Then replay what was missed.
5. **One field, one writer.** If there must be two, write down who wins.
