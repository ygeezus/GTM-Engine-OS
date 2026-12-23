# Campaign Launch Checklist

Final QA before any campaign goes live. Every item must pass.

---

## Infrastructure Check

- [ ] Domains have been warming for 14+ days minimum
- [ ] DMARC, SPF, DKIM all configured and passing (use MXToolbox to verify)
- [ ] Inboxes are Google Workspace or Microsoft 365 (no SMTPs)
- [ ] 2-3 inboxes per domain, 3+ domains per campaign
- [ ] PlusVibe warmup stats healthy (check via `/check-email-account-health`)
- [ ] Daily send limits set: 30-50/day per inbox
- [ ] Sending schedule: Mon-Fri, business hours in prospect's timezone
- [ ] Senders are spread across more than one provider

---

## List Quality Check

- [ ] All emails verified through Blitz API (no unverified sends)
- [ ] Test batch shows almost no bounces
- [ ] No catch-all domains in primary send (segment separately or remove)
- [ ] Duplicate check: no duplicate emails in the campaign
- [ ] Company names cleaned (no "Inc.", "LLC", weird characters)
- [ ] First names cleaned (no blanks, no "null", proper capitalization)
- [ ] Lead count loaded: start with 200-500 for first batch
- [ ] ICP score attached: only sending to 7+ score leads

---

## Copy Check

- [ ] Run all copy through `/spam-guard` — zero flags
- [ ] Gmail variant: under 75 words (count every version)
- [ ] Outlook variant: under 55 words (if Outlook-heavy audience)
- [ ] No links in any email (none — not even "dot com" format for Email 1-3)
- [ ] No direct signal references ("saw you hired" / "congrats on funding")
- [ ] Lowercase subject lines, 2-5 words
- [ ] One CTA per email
- [ ] No sender name/signature in body
- [ ] No emojis in subject or body
- [ ] Spintax resolved properly (test 5 renders)
- [ ] Personalization tokens all have fallback values
- [ ] Max 3 emails in sequence
- [ ] Each email has a distinct angle (not just "bumping this")
- [ ] Client has approved all copy

---

## Test Send Check

- [ ] Send 10 test emails to internal Gmail addresses
- [ ] Send 5 test emails to internal Outlook addresses
- [ ] Verify: tokens render correctly
- [ ] Verify: no broken formatting
- [ ] Verify: lands in inbox (not spam/promotions)
- [ ] Verify: subject line looks right
- [ ] Verify: email reads well on mobile

---

## Go-Live Protocol

### First 24 Hours
- [ ] Launch to first 200-500 leads only
- [ ] Check PlusVibe dashboard every 4 hours for:
  - Bounces. Any rise is a warning
  - Spam complaints (red flag if >0)
  - Replies, compared with similar past campaigns
- [ ] If bounces rise: PAUSE immediately, audit list
- [ ] If spam complaints: PAUSE immediately, audit copy + list

### Day 2-3
- [ ] If Day 1 healthy: scale to next batch (500-1,000)
- [ ] Begin reply management (several times a day)
- [ ] Categorize replies: positive, negative, OOO, wrong person
- [ ] Positive replies: route to client's meeting booker within 2 hours
- [ ] Negative replies: mark as opted out, remove from future sends

### Day 7 (First Optimization)
- [ ] Pull campaign stats: sent, delivered, replied, meetings
- [ ] Calculate reply rate by email step (Email 1 vs 2 vs 3)
- [ ] If messages arrive but nobody answers: check the list, then the message
- [ ] If people answer but do not book: problem is reply handling
- [ ] Share first-week report with client
- [ ] Decide: continue as-is, adjust copy, adjust targeting, or pause

---

## Red Flags (Stop Campaign Immediately)

| Signal | Action |
|--------|--------|
| Bounces rise | Pause. Audit list. Re-verify emails. |
| Spam complaints > 0 | Pause. Audit copy + sending patterns. |
| Domain blacklisted | Stop. Retire domain. Investigate cause. |
| No replies after the planned sample | Pause. Review targeting + copy. Don't just send more. |
| Client unhappy with copy tone | Pause. Rewrite. Get explicit approval before resuming. |
