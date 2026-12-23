---
name: win-loss-analysis
description: "Find why deals are won and lost from CRM, calls and billing, then turn it into ICP rules and changes to the GTM system. Start here before any targeting work. Use for: win/loss, closed-won analysis, why do we lose, deal patterns, who is our best customer."
---
# Win/Loss Analysis

Every other skill in this repo depends on this one. If deal history says one thing and targeting says another, one of them is wrong.

| You have | Use |
|---|---|
| CRM deals only, need an answer today | This skill |
| Deals, calls and billing, need evidence per account | `/dossier-data-auditor`, `/dossier-builder`, then `/win-loss-rewind` |

## 1. Check the data first
- Pull **won and lost** deals. Studying only wins hides what kills deals.
- Report the count, date range and missing fields. Under 30 closed deals, call every finding a hypothesis.
- Separate self-serve from sales-led deals. They are different motions.
- Remove test deals, duplicates and bulk-closed records. A mass "closed lost" cleanup is not a buyer decision.

## 2. Capture per deal
Segment, size, source, trigger event, champion title, economic buyer title, stakeholders, amount, days to close, competitor, stated reason, **reason in the buyer's words** with a source.

The CRM reason is often a rep's guess. Prefer the call or email.

## 3. Make five cuts
1. **Win pattern:** segment, source, trigger, champion. Show the win rate **and** the count.
2. **Loss pattern:** competitor, no decision, budget, champion left, poor fit. Mark each as preventable or not.
3. **Speed:** fastest deals against slowest.
4. **Size:** top quarter against bottom quarter.
5. **Retention:** which wins stayed and grew. A deal that churns is not a model customer.

## 4. Compare with a baseline
"60% of wins are SaaS" means nothing if 60% of the pipeline is SaaS. Report the **win rate against the pipeline mix**. Look only at facts known *before* the deal closed.

## 5. Change the system
| Finding | Change |
|---|---|
| A trigger comes before fast wins | Add it to `/buying-window` |
| A segment wins but churns | Lower its fit score |
| A title champions most wins | Change the default persona |
| One competitor recurs in losses | Update `/competitive-battlecard` |
| Losses are poor fit found late | Add a disqualifier to the ICP |

## Output
Ideal deal in one paragraph, top three win and loss predictors with counts and quotes, preventable-loss rate, changes with owners, and what the data cannot tell you. Save to `wiki/syntheses/`.

## Cadence
Monthly: read new wins and losses. Quarterly: all five cuts. Test a change before you restructure around it.
