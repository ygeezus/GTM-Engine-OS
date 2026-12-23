---
name: pull-results
description: "Pulls campaign metrics (sent, open, reply, interested, bounce, unsubscribe rates) from PlusVibe for one or all active campaigns, flags campaigns that need attention, and logs results with deltas to the client campaign log. Use at end of day or week, before a client check-in, or after a campaign runs 3+ days. Trigger phrases: \"pull results\", \"how's the campaign doing\", \"get campaign stats\", \"update metrics\""
---

# Pull Results — Campaign Metrics Pull & Log

## When to Use
- User says "pull results", "how's the campaign doing", "get campaign stats", "update metrics"
- End of day or week to snapshot campaign performance
- Before a client check-in to have fresh numbers
- After any campaign has been running 3+ days

## How to Run

Say: **"Pull results for [CAMPAIGN NAME or CLIENT NAME]"**

Or just: **"Pull results"** to pull for all active campaigns.

## Process

1. **Identify active campaigns:**
   - Check PlusVibe MCP (list_campaigns, get_campaign_summary)
   - Ask user if campaigns are on Instantly or Smartlead (pull manually if needed)

2. **Pull metrics for each campaign:**
   - Emails sent (total + today)
   - Open rate
   - Reply rate (total replies + interested replies)
   - Bounce rate
   - Unsubscribe rate
   - Meetings booked (ask user — not always in ESP)

3. **Flag any campaigns below threshold:**
   - Fewer replies than similar past campaigns
   - Bounces or opt-outs rising
   - One mail provider much worse than the rest
   - No real interest after the planned sample

4. **Log results:**
   - If client folder exists: update `06-Clients/{Name}/Campaign-Log.md` or equivalent
   - If prospects/ structure: update `prospects/campaign-results/`
   - Always include date, campaign name, and delta vs last pull

5. **Output summary to terminal**

## Tools Required
- **PlusVibe MCP** — get_campaign_summary, get_campaign_stats, list_campaigns
- **File system** — Read/write campaign logs

## Output Format

```
CAMPAIGN RESULTS — [Date]

[Campaign Name]
Status: Active (Day X)
Sent: X,XXX | Opens: XX% | Replies: XX% | Bounces: X.X%
Interested replies: X | Meetings: X
⚠️ [Any flags]

[Campaign Name 2]
...

SUMMARY:
- Total active campaigns: X
- Total replies this period: X
- Campaigns on track: X
- Campaigns needing attention: X
```

## Context Files to Reference
- `knowledge/silent-failures.md` — Common ESP issues
- `sops/deliverability-issues.md` — If deliverability flags appear
