# Working across clients

A private workspace template. Copy it once for each client, so their facts, lists and results never mix.

One shared system, one private folder per client.

```bash
cp -R clients/_template clients/<name>
```

| Shared by everyone | Kept inside the client folder |
|---|---|
| Skills, SOPs, ontology, tests | ICP, offers, proof and voice |
| General lessons, with no names | Results, transcripts, CRM exports |
| Default limits and safety rules | Exceptions, with a reason and a date |

## Rules
1. Client folders are ignored by Git. Only `_template` is tracked.
2. Name the client in every run. Never infer it from the last session.
3. Use each client's own keys, sending accounts and suppression list.
4. A lesson moves to `knowledge/` only after you remove names, numbers and anything that identifies the client.
5. If a client rule conflicts with a default, the client rule wins and is written down.

## Same engine, different start
| Motion | Start with | Watch |
|---|---|---|
| Sales-led SaaS | Win/loss, then signals | Meetings held, win rate |
| Product-led | `product-signals-to-crm` | Qualified accounts, upgrade rate |
| Agency or services | Offer and proof | Positive replies, close rate |
| Local or trades | `tam-directory-map` | Coverage, connect rate |
| Fundraising or partnerships | A small researched list | Conversations held |
