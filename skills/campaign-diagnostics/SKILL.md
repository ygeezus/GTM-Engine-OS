---
name: campaign-diagnostics
description: Diagnose why a cold email campaign is underperforming. Analyzes 8 failure patterns (copy length, links, CTAs, offer, targeting, timing, deliverability, tone) against working benchmarks. Use when user says "diagnose campaign", "why no replies", "campaign not working", "low reply rate", "fix my campaign", or "campaign performance". Outputs specific fixes with rewritten copy.
---

# Campaign Diagnostics

Systematic diagnosis of cold email campaign performance against 8 proven failure patterns.

## Diagnostic Intake

Before diagnosing, gather these metrics:

```
Required:
- Open rate (%)
- Reply rate (%)
- Bounce rate (%)
- Total leads in campaign
- Number of emails in sequence
- Full copy of all emails (subject + body)

Helpful:
- Spam rate (if known)
- Which sending platform
- Domain age and warmup duration
- Target ICP description
- How the list was built
```

## Benchmarks

Compare with your own history. Open rates are unreliable because mail clients preload images.

| Signal | Healthy | Look closer |
|---|---|---|
| Delivery | Few bounces, almost no complaints | Bounces rise, or one provider is worse than the rest |
| Attention | In line with your past campaigns | Clearly below them |
| Replies | Real questions and interest | Silence, or mostly annoyed replies |
| Fit | The right people answer | "Wrong person" is common |

## The 8 Problems

### 1. Copy Too Long
**Symptoms:** Decent open rate, low reply rate
**Rule:** Gmail <75 words. Outlook <55 words. Single-sentence Outlook variant always worth testing.
**Fix:** Cut ruthlessly. Every sentence must earn its place. If you can remove a sentence and the email still works, remove it.

### 2. Links in Emails
**Symptoms:** Open rate drops over time, spam placement increases
**Rule:** No links in ANY email until prospect replies. Not just Email 1 — ALL emails. Write URLs as plain text (`example (dot) com`).
**Fix:** Remove every hyperlink, tracking link, unsubscribe link, calendar link, Loom link. ALL of them.

### 3. Too Many CTAs
**Symptoms:** Replies are confused or ask "what do you want?"
**Rule:** One CTA per email: reply. That's it.
**Fix:** Remove booking links, calendar links, "check out our site" — the only CTA is a question that invites a reply. Best format: "Would it be useful if...?"

### 4. Weak Offer / Unclear Value
**Symptoms:** Good open rate, near-zero reply rate, no negative replies either
**Root cause:** Prospect reads the email, understands it, and feels nothing. No compelling reason to respond.
**Fix:** Lead with the PROBLEM, not your product. The prospect should think "yes, I have that problem" in the first sentence. Bridge to your solution in one sentence.

### 5. Wrong List / Bad Targeting
**Symptoms:** High bounce rate, lots of "wrong person" replies, low open rate
**Root cause:** List quality is the #1 driver of campaign performance. Plain copy with clean lists beats bad personalization.
**Fix:** Re-validate the ICP. Check: Are these actually decision-makers? Is the company size right? Is the industry match real or just a tag?

### 6. Bad Timing / Wrong Schedule
**Symptoms:** Open rate varies wildly by day, certain cohorts never open
**Fix:** Send Tue-Thu, 8-10am recipient's timezone. Avoid Monday morning and Friday afternoon. Space follow-ups 4 days apart minimum.

### 7. Deliverability Issues
**Symptoms:** Far fewer opens than usual, a sudden drop in performance, emails going to spam
**Root cause:** Infrastructure problem, not copy problem.
**Fix:** Check in order:
1. DNS records (SPF/DKIM/DMARC/PTR)
2. Domain age (minimum 2 weeks warmup, ideal 6 weeks)
3. Sending volume (max 20/day per mailbox)
4. Mailbox provider split (compare Google and Microsoft recipients separately)
5. Any links in emails (remove ALL)
6. Spam trigger words (run `/spam-guard`)

### 8. Tone/Voice Mismatch
**Symptoms:** Opens are fine, replies are hostile or dismissive
**Root cause:** Copy sounds like marketing, not a human. Or too casual for enterprise.
**Fix:** Write like a text to a colleague, not a press release. Exception: HR, IT, and marketing professionals sometimes respond to storytelling. Always test.

## Decision tree

1. **Is it arriving?** If bounces are high or one provider is much worse, fix delivery first (problem 7) and check the list (problem 5).
2. **Is it noticed but not answered?** Look at the offer (problem 4), then length (problem 1).
3. **Are the wrong people answering?** Fix targeting (problem 5).
4. **Are answers mostly annoyed?** Look at tone (problem 8) and the ask (problem 3).
5. **Did it work before and then fade?** Check reputation (problem 7), then whether the audience is used up.

## Output Format

After diagnosis, provide:

1. **Primary problem identified** (which of the 8)
2. **Evidence** (which metrics point to this)
3. **Specific fix** (not generic advice)
4. **Rewritten copy** (if copy is the issue) — must pass `/spam-guard` before approval
5. **Secondary problems** (if multiple issues compound)

## Critical Rules
- Max 3 emails per sequence. Most replies come from Email 1.
- Remove generic AI first lines. No personalization beats fake personalization.
- Never reference intent signals directly in copy. Use them for targeting only.
- Run `/spam-guard` on ALL rewritten copy before presenting to user.
- Plain copy with clean lists beats bad personalization every time.
