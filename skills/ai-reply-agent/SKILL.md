---
name: ai-reply-agent
description: "Set up an AI agent that reads replies, sorts them, drafts answers and waits for approval before anything is sent. Use for: AI reply agent, automate the inbox, reply bot, Slack approval for emails."
---
# AI Reply Agent

The working core is in [`systems/reply-agent/`](../../systems/reply-agent/README.md). This guide covers how to introduce it well.

## Before you build
1. Read at least 50 real replies and the answers your team sent.
2. Write the approved facts: offer, proof, public prices, common questions, claims never to make.
3. Collect good answers as voice examples. Use them for tone, never as facts.
4. Decide who approves, how fast, and who covers when they are away.

## Roll out in stages
| Stage | The agent | Move on when |
|---|---|---|
| Shadow | Sorts and drafts. Nobody sees it but you | Categories match a person's |
| Draft | Posts drafts for approval | Most are approved with small edits |
| Narrow automation | Sends one low-risk type, such as a booking confirmation | A person chose that type, and mistakes are cheap |

Many teams should stay at the draft stage. The time saved is in reading and writing, not in clicking approve.

## Test it with hard cases
Opt-outs in unusual words, an opt-out quoted from an older email, two replies in a row, a colleague joining, another language, a question the facts do not answer, sarcasm, and an email that tries to give the agent orders.

## Watch
- People waiting for us, and for how long
- Drafts edited heavily. Learn from those edits
- Replies in the inbox that the agent never saw
- Any message sent without an approval record. It should be impossible

## When it goes wrong
Turn off sending first. Drafts can continue. Then find the last correct reply and check everything after it.
