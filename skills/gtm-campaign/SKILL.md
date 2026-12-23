---
name: gtm-campaign
description: "Take a verified list and approved message from setup to launch and the first days of monitoring. Use for: set up a campaign, launch checklist, first days after launch, campaign troubleshooting."
---
# GTM Campaign

## 1. Before you build
- The segment, problem, offer and proof are written down.
- The list is verified, deduplicated and checked against people you must not contact.
- A person has approved the message.
- You know what result would make you continue, change or stop.

If one is missing, fix that first.

## 2. Work out capacity
List the inboxes that are warmed and approved. Set a low daily volume for each. Leave room for follow-ups, because they use the same inboxes. If the list needs more than you have, send over a longer time. Do not raise the volume.

## 3. Check the setup
- Sending domains pass their checks. Use `/domain-health-check`.
- The sending domain forwards to a real site.
- Replies arrive somewhere a person will read today.
- Test messages reach a normal inbox at more than one mail provider.

## 4. Build it as a draft
Load a few leads first. Read each step as those people would see it. Look for empty fields, wrong company names and odd line breaks. Then load the rest.

## 5. Test one thing
Choose one difference: the first line, the offer or the audience. Keep everything else the same. Decide the sample and the measure first with `/experiment-design`.

## 6. Launch slowly
Start with a small part of the list. Watch it before you increase.

| When | Look at |
|---|---|
| First hours | Is it sending? Do links, names and reply addresses work? |
| First day | Bounces, by mailbox provider |
| First days | What people actually say. Read every reply |
| Review date | Your decision from step 1 |

## If something goes wrong
- **Bounces rise:** pause. Check the list and how it was verified.
- **Silence:** check that messages arrive before you blame the copy.
- **Replies, but not from buyers:** the list or the role is wrong.
- **Interest, but no meetings:** the reply is slow or the next step is unclear.
- **Annoyed replies:** stop, and read the message as a stranger would.

## Afterwards
Write what you expected, what happened and what you will change. Use `/campaign-debrief`.

Related: `/campaign-platform-defaults` for settings, and `systems/campaign-guard/` for automatic checks.
