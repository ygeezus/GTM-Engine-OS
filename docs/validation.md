# What has been tested

| Part | State |
|---|---|
| First-batch pipeline, routing, buying window, outcome audit, job freshness | Automated tests on fictional data |
| Reply agent, signal engine, enrichment, campaign guard, meeting handoff, CRM sync, learning loop | Automated tests of the core logic. Tool connections are not included |
| Win/loss engine, dossiers, evidence packets, judge | Upstream test suites and an offline replay |
| Ontology, catalog, links and skill metadata | Checked by `make check` |
| Live calls to HubSpot, enrichment, model and sending tools | **Not** covered by tests. Try them in a sandbox or on 10 rows |
| Slack agent, product and billing sync, scheduler sync | Reference designs |
| Signal weights, decay and thresholds | Starting guesses. Replace them with your own data |
| Skills written as guides | Instructions for an agent, not proof that an integration works |

Vendor limits, prices and field names change. Check current docs before a large run.
