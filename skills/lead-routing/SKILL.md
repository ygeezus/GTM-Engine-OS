---
name: lead-routing
description: "Design, test and audit lead and account routing across a CRM and a scheduler. Covers rule order, capacity, time off, fallback owners and drift. Use for: lead routing, round robin, territory change, wrong rep got the lead, Chili Piper."
---
# Lead Routing

## Rule order
1. Existing relationship: open deal, customer or named account owner
2. Territory or segment
3. Round robin among reps who are active and have capacity
4. Fallback queue with a named human owner

Match at **account** level first, so two people from one company do not reach two reps.

## Use the router
Rules live in a JSON file. The first match wins, and each decision records its reason.
```bash
python3 skills/lead-routing/scripts/route.py --config skills/lead-routing/fixtures/config.json --leads skills/lead-routing/fixtures/leads.json
```
Use it to replay last month's leads against new rules **before** a territory change.

## Keep two systems in step
A CRM and a scheduler that each hold routing rules will drift.
- Choose one source for segment and territory. Generate or check the other from it.
- After each change, send one test lead per rule through both paths and compare the owner.
- Check weekly for inactive reps, empty queues and fallback volume. Rising fallback volume means a rule broke.

## Change checklist
Old rule, new rule, who approved it, effective date, what happens to open records, replay result, rollback.

**Status:** the router is tested code. The scheduler steps are a reference design. Confirm them against your vendor's docs.
