# Deliverability troubleshooting

Find out **where** mail is failing before you change anything.

## First questions
1. Did it fail everywhere, or for one mail provider, domain or campaign?
2. When did it start, and what changed just before?
3. Are messages rejected, sent to spam, or arriving and ignored?

## Match the symptom
| Symptom | Likely causes | First step |
|---|---|---|
| Many hard bounces | Unverified, old or guessed addresses | Pause. Verify the rest again |
| Goes to spam everywhere | New domain, sudden volume, broken records | Stop increasing. Check the records |
| Goes to spam at one provider | Reputation with that provider | Lower volume there. Test plain messages |
| Results fell slowly | Tired copy or audience | Refresh the message and the list |
| Results fell suddenly | Blocklist, complaint, disconnected inbox | Check each sender separately |
| Arrives, but no answers | Wrong person, problem or ask | This is not deliverability. Fix the campaign |
| Many opt-outs | Poor targeting or too many messages | Narrow the audience. Send less |

## Check in this order
1. **Records:** MX, SPF, DKIM and DMARC.
2. **Senders:** age, warmup, volume and connection.
3. **List:** source, age and verification.
4. **Content:** links, images, attachments, tracking and misleading subjects.
5. **Behavior:** sudden jumps, repeated text, too many follow-ups.

## Recover
1. **Stop** the affected senders. Leave healthy ones alone.
2. **Find the cause.** Do not start again until you can name it.
3. **Fix one thing.**
4. **Return slowly** with your best contacts and a plain message.
5. **Replace the domain** only if it does not recover, and only after you know why it failed.

## Prevent it
Verify every list, keep volume low, make it easy to say stop, act on complaints at once, and look at results by provider every week.
