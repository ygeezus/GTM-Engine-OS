# Architecture

## One loop
Each stage has one question, one output and one place to look. The last stage feeds the first.

```mermaid
flowchart LR
    W["1 Win/loss"] --> I["2 ICP and ontology"]
    I --> L["3 Market and lists"]
    L --> Q["4 Qualify and enrich"]
    Q --> T["5 Signals and priority"]
    T --> O["6 Offers and creative"]
    O --> C["7 Campaigns"]
    C --> R["8 Replies and routing"]
    R --> S["9 Sales and CRM"]
    S --> M["10 Measure and learn"]
    M -->|"what changed"| W
```

| Stage | Question | Output | Start with |
|---|---|---|---|
| 1 Win/loss | Why do we win and lose? | Predictors with quotes | `win-loss-analysis` |
| 2 ICP and ontology | Who fits, and what do our words mean? | Gates, tiers, definitions | `icp-architect`, `gtm-ontology` |
| 3 Market and lists | Where are they? | Sourced company list | `list-builder`, `tam-directory-map` |
| 4 Qualify and enrich | Do they fit, and can we reach them? | Verified contacts, reasons for removals | `company-icp-classifier`, `email-verify` |
| 5 Signals and priority | Why now? | Ranked queue | `buying-window`, `trigger-library` |
| 6 Offers and creative | Why reply? | Offer, copy, sample or lead magnet | `offers`, `lead-magnet-builder` |
| 7 Campaigns | Is it safe to send? | Approved campaign | `campaign-platform-defaults` |
| 8 Replies and routing | Who acts, and how fast? | Owner, next step | `ai-reply-agent`, `lead-routing` |
| 9 Sales and CRM | What happened? | Clean records and call evidence | `hubspot-operations`, `meeting-prep-dossier` |
| 10 Measure and learn | What do we change? | Decision, updated rule | `experiment-design`, `add-learning` |

## Systems

```mermaid
flowchart TB
    subgraph IN["Inputs"]
        P["Product usage"]
        B["Billing"]
        E["Enrichment"]
        K["Calls"]
        F["Forms and replies"]
    end
    IN --> J["Hosted jobs<br/>idempotent, logged"]
    J --> H["CRM<br/>one owner per field"]
    H --> RT["Routing"]
    RT --> SL["Slack and rep queue"]
    A["Agents and skills"] -->|"read, propose"| H
    X["Person"] -->|"approve"| A
    H --> D["Win/loss and reporting"]
    AU["Outcome audit<br/>runs outside the jobs"] -.-> H
    AU -.-> J
```

The working parts are in [`systems/`](../systems/README.md).

## Boundaries
| Layer | May do | May not do |
|---|---|---|
| Code | Filters, math, limits, dedupe, routing | Judge meaning |
| Model | Classify, extract, draft, with evidence | Send, spend or overwrite |
| Person | Approve, qualify, set strategy | Copy data by hand |

## Design rules
| Rule | Why |
|---|---|
| Test 10 rows first | An error costs little on row 1 and a lot on row 100,000 |
| Keep raw responses | A dropped field costs a second lookup |
| Unknown goes to review | A guess looks the same as a fact later |
| Limits live in code | A written limit is easy to skip |
| One writer per field | Two writers cause silent conflicts |
| Verify at the destination | "Success" can still mean nobody got the lead |
| Any change needs a new approval | Approval covers the version that was seen |
