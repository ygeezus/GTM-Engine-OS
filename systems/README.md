# Systems

The parts of a modern go-to-market team that should keep running when nobody is watching. Each folder holds small working code, tests and a guide to connecting it to your tools.

```mermaid
flowchart LR
    S["Signal engine"] --> W["Enrichment<br/>waterfall"] --> G["Campaign guard"] --> R["AI reply agent"] --> M["Meeting handoff"]
    R --> C["CRM sync"]
    M --> C
    C --> L["Learning loop"]
    L -->|"better signals, offers and rules"| S
    X["Monitoring"] -.-> S
    X -.-> R
    X -.-> C
```

## Working code here

- [**Signal engine**](signal-engine/README.md): who to talk to now, and why
- [**Enrichment waterfall**](enrichment-waterfall/README.md): find contact details without overspending
- [**Campaign guard**](campaign-guard/README.md): stop a bad launch, pause a harmful campaign
- [**AI reply agent**](reply-agent/README.md): sort replies, draft answers, send only what a person approved
- [**Meeting handoff**](meeting-handoff/README.md): tell the right rep once, with context
- [**CRM sync**](crm-sync/README.md): keep records current without overwriting people
- [**Learning loop**](learning-loop/README.md): decide what to keep, change or stop
- [**n8n watchdog**](n8n-watchdog/README.md): notice when automations stop

Three more live with their skills: [lead routing](../skills/lead-routing/SKILL.md), [CRM outcome audit](../skills/crm-outcome-audit/SKILL.md) and [job freshness](../skills/automation-reliability/SKILL.md).

```bash
make systems      # run every sample. Nothing is sent
```

## What a complete setup needs

| Capability | Question it answers | Here |
|---|---|---|
| Company brief and ontology | Do people and agents share the same facts? | [company](../company/README.md), [ontology](../ontology/gtm.yaml) |
| CRM as the main record | Who owns this, and what happened? | [CRM sync](crm-sync/README.md) |
| Win/loss | Why do we win? | [win-loss-analysis](../skills/win-loss-analysis/SKILL.md) |
| Signals | Why now? | [Signal engine](signal-engine/README.md) |
| Data and enrichment | Can we reach the right person? | [Enrichment waterfall](enrichment-waterfall/README.md) |
| Sending and reputation | Will it arrive, and is it safe? | [Campaign guard](campaign-guard/README.md) |
| Suppression | Who must we not contact? | [Campaign guard](campaign-guard/README.md), [AI reply agent](reply-agent/README.md) |
| Reply handling | Who is waiting for us? | [AI reply agent](reply-agent/README.md) |
| Inbound response | Did a person answer in time? | [inbound-lead-response](../skills/inbound-lead-response/SKILL.md) |
| Routing | Who should act? | [lead-routing](../skills/lead-routing/SKILL.md) |
| Meetings | Did it happen, and was the rep ready? | [Meeting handoff](meeting-handoff/README.md) |
| Product and billing data | Who is growing or slipping? | [product-signals-to-crm](../skills/product-signals-to-crm/SKILL.md) |
| Approvals | Who said yes to this exact version? | [AI reply agent](reply-agent/README.md) |
| Monitoring | Is it still working? | [n8n watchdog](n8n-watchdog/README.md), [automation-reliability](../skills/automation-reliability/SKILL.md) |
| Learning | What do we change? | [Learning loop](learning-loop/README.md) |

## Build it in this order
1. **Foundations:** company brief, ontology, CRM owners and a suppression list.
2. **Answer people first:** AI reply agent and inbound response. Leads you already have are waiting.
3. **Protect yourself:** campaign guard and monitoring.
4. **Create pipeline:** one [motion](../motions/README.md), with the signal engine and enrichment.
5. **Close the gaps:** meeting handoff and CRM sync.
6. **Improve:** learning loop and win/loss, every week and every quarter.

## Rules every system follows
- The core logic is plain code that you can test without any account.
- Tools connect at the edges, so you can replace a vendor.
- Running it twice causes no harm.
- Uncertain cases go to a person.
- Nothing sends, spends or deletes on its own. The one exception is pausing a harmful campaign.

These are starting points, not finished products. Add your own connections, database, secrets and access rules before real use.
