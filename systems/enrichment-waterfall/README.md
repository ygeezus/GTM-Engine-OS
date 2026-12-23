# Enrichment waterfall

Finds a missing contact detail by asking sources in order, from cheapest to most expensive. It stops at the first answer that passes a check.

```bash
python3 systems/enrichment-waterfall/waterfall.py
```

## What it protects you from
- **The wrong person.** An email at another company is rejected, even if it works.
- **A surprise bill.** The budget is checked before every call.
- **False gaps.** A provider outage is marked `retry`, not "no email".
- **Lost data.** Every raw answer can be saved, so you never pay twice for a field you dropped.

## Connect it
Write one small function per provider that takes a person and returns `{"email": ...}` or `None`. Start with your CRM at no cost. Then compare providers on people you already know, using the counts it prints.

Verify every email afterwards. See [email-verify](../../skills/email-verify/SKILL.md).

**Status:** tested with sample providers. Real provider connections are yours to add.
