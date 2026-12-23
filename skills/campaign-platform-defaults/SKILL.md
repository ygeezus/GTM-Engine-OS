---
name: campaign-platform-defaults
description: "Set safe defaults for email and LinkedIn sending tools before launch: inboxes, limits, variables, tracking, stop rules and draft-first checks. Works for EmailBison, PlusVibe, Instantly, Smartlead or HeyReach. Use for: set up a campaign, campaign settings, launch checklist."
---
# Campaign Platform Defaults

| Setting | Default |
|---|---|
| Status | Draft. A person launches it |
| Senders | Only warmed inboxes from an approved list |
| Daily volume | Low per inbox, raised slowly |
| Open and click tracking | Off, unless you have a reason |
| Links in first email | None |
| Stop on reply | On, across every channel |
| Schedule | Recipient's business hours |
| Bounce rule | Pause and investigate at 2 to 3% |

## Variables
- Merge syntax differs by platform. Render 10 real leads and read them.
- Check every lead for empty values, `None`, leftover braces and placeholder names.
- Test what an upsert does to fields it does not mention. Some platforms **erase** them, which can break another live campaign. Read, merge, then write.

## Before launch
1. Preview each step and variant with real data.
2. Compare the lead count with the source file.
3. Check for people who are in two live campaigns.
4. Check opt-outs and customers.
5. Get approval for the exact copy, list and inboxes. **Any change after approval needs a new approval.**

## After launch
Check bounces the same day. Read the first replies yourself.
