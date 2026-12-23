---
name: automation-reliability
description: "Move GTM scripts, bots and syncs to production and prove they still work: hosting, secrets, retries, idempotency, monitoring and incident response. Use for: productionize this script, the automation stopped, monitor our jobs, key rotation, silent failure."
---
# Automation Reliability

Most GTM automation does not crash. It stops quietly, and a rep notices days later.

## Production checklist
- [ ] Named owner, purpose and docs page
- [ ] Runs on a host, not a laptop, with a pinned version
- [ ] Secrets in one store, with a list of every service that uses each one
- [ ] Safe to run twice (idempotency key or processed marker)
- [ ] Retries with backoff on 429 and 5xx. Stops loudly on 401, 402 and 403
- [ ] Dry-run mode, spend cap and row cap
- [ ] Failed items saved so they can be replayed
- [ ] An **outcome check** that runs outside the system it watches

## Measure the outcome
| Weak check | Better check |
|---|---|
| The process is up | Newest **finished** run is recent |
| Health endpoint returns 200 | A real authenticated call works |
| The workflow says success | The record exists in the CRM with an active owner |
| No errors logged | Count at the source equals count at the destination |

```bash
python3 skills/automation-reliability/scripts/freshness.py --jobs skills/automation-reliability/fixtures/jobs.json --now 2026-01-15T12:00:00Z
```
It uses the last *finished* success. A stuck queue keeps creating new start times, so a check on start time stays green while nothing runs.

## Rotate a key
List the consumers, add the new key, redeploy each consumer, make a real call from each one, then revoke the old key. A forgotten container fails later, in silence.

## Incident steps
1. Compare source and destination. Find the last good record.
2. Stop the damage. Pause writers if they make it worse.
3. Find the cause before you restart. A restart can hide the evidence.
4. Fix, replay the gap, and reconcile the counts.
5. Add the check that would have caught it. See `knowledge/silent-failures.md`.
