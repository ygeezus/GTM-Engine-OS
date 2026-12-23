# GTM engineer role map

What the job usually asks for, and where to see it here. The last column is honest on purpose.

| Responsibility | Look at | State |
|---|---|---|
| Own the CRM end to end | `hubspot-operations`, `crm-outcome-audit`, `systems/crm-sync` | Audit is tested offline. Guidance comes from production API work |
| Lead and account routing | `lead-routing` | Router is tested code. Scheduler sync is a reference design |
| Move automation to real infrastructure | `automation-reliability`, `knowledge/silent-failures.md` | Tested check. Practices come from production incidents |
| Build agents, skills and MCP tools | `gtm-slack-agent`, `skill-eval`, this repo | Skills are working. The Slack agent is a reference design |
| Run an AI reply agent and approvals | `systems/reply-agent` | Core is tested code. Connections are yours to add |
| Connect product and billing data | `product-signals-to-crm`, `ontology/` | Reference design |
| Enrichment | `enrichment-pipeline`, `company-icp-classifier` | Built from production practice |
| Support campaigns | `signal-campaign-builder`, `buying-window` | Ranking is tested code. Sample weights are not measured |
| Keep docs true | `foundation/wiki-pattern.md`, `wiki-lint`, `gtm-ontology` | Working |
| Improve win rate | `win-loss-analysis`, `win-loss-rewind` | Offline replay on fictional data |

## A first 30 days
1. **Week 1:** list every automation, its owner, its credentials and the fields it writes. Interview reps.
2. **Week 2:** find fields with more than one writer. Run the outcome audit. Fix what loses leads.
3. **Week 3:** add outcome checks to the jobs that matter most. Agree on definitions.
4. **Week 4:** move the riskiest job to hosted infrastructure, with a replay and a rollback.
