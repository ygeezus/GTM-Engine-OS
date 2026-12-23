---
name: gtm-enrichment
description: "Plan and run contact enrichment: check inputs, choose providers, order them, verify results and hand off a clean list. Use for: enrich this list, choose an enrichment provider, plan a waterfall, low find rate."
---
# GTM Enrichment

`/enrichment-pipeline` runs the job. This skill decides how the job should run.

## 1. Look at the input
- What do you have: domain, name, LinkedIn URL, or only a company name?
- Which fields does the campaign truly need? Do not buy the rest.
- What is already in the CRM or an older list?

Weak inputs give weak results. Resolve the company domain and the person's profile first.

## 2. Qualify before you pay
Remove poor-fit companies, customers, competitors and duplicates before you look up a single contact. This saves more than any discount.

## 3. Choose the approach
| Situation | Approach |
|---|---|
| Large list, simple message | One main provider, accept some gaps |
| Good-fit list, normal campaign | Main provider, then a second for the gaps |
| Few accounts that matter a lot | Several providers, then research by hand |

## 4. Order the providers
Test each one on people you already know. Compare **correct** answers, not answers. Start with the one that costs least per correct answer in your market. See `knowledge/enrichment-waterfall.md`.

## 5. Match the segment
- **Small local businesses:** maps, directories and the website often beat contact databases. The phone may be the better channel.
- **Large companies:** titles vary, and security filters are strict. Confirm the person's exact role and plan for LinkedIn or calls.
- **Recruiting and staffing:** people move often. Check the current employer every time.

## 6. Run and verify
Try a small sample, read it by eye, then run the rest with a spending limit. Verify every email afterwards.

## When results look wrong
| Problem | Check first |
|---|---|
| Few contacts found | Domains, titles that are too narrow, provider coverage in that region |
| Many fail verification | Guessed emails, old data, a verifier outage |
| Cost climbing | Poor-fit rows, repeated lookups, a provider that rarely answers |
| Right email, wrong person | Shared inboxes, old employers, similar names |

## Hand off
The list, the removed rows with reasons, the source of each contact, what it cost, and what is still missing.
