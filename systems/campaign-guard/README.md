# Campaign guard

Two checks that protect your reputation: one before a campaign starts, one while it runs.

```bash
python3 systems/campaign-guard/guard.py
```

## Before launch
It reads every message as every lead would see it, and stops for:
- senders that nobody approved
- people who opted out, are customers, or are in another live campaign
- unverified, shared or duplicate addresses
- empty names, `None`, or leftover merge tags

An empty result means **ready for a person to approve**. It does not launch anything.

## After launch
`should_pause` watches bounces and complaints. Run it hourly. Let it pause a campaign alone, but never let it resume one. A person finds the cause first.

The limits are cautious starting points. Set your own.

**Status:** tested on sample data. Connect your sending tool to fetch campaigns and pause them.
