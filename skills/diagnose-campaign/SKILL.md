---
name: diagnose-campaign
description: Diagnose a cold email campaign against 8 proven failure patterns, apply the 4-lever fix sequence, and output a prioritized action plan. Use when a campaign is underperforming or before launch.
---

# GTM Campaign Diagnostics

Diagnose any cold email campaign against 8 documented failure patterns and the 4-lever fix sequence. Returns: problems found, severity, specific fixes in priority order, and recommended next action.

## When to Use

- A campaign is live but producing below-average results
- Before launching a new campaign to catch issues early
- After a client shares copy or campaign setup for review
- When reply rates drop on a previously working campaign

## What to Ask For First

If not provided, ask for:
1. **Email copy** — subject line + body for all steps in the sequence
2. **Sequence length** — how many emails, timing between them
3. **ICP definition** — job titles, company size, industry
4. **Current metrics** — send volume, positive reply rate, human reply rate, bounce rate (if known)
5. **TAM size** — approximate number of contacts in the addressable market

---

## The 8-Problem Diagnostic Framework

Run every campaign through all 8 checks. Score each: **FAIL** / **WARN** / **PASS**.

### Problem 1: Email Length
- Gmail recipients: must be under 75 words
- Outlook recipients: must be under 55 words (test single-sentence variant for enterprise)
- Data-backed optimal range: short enough to read in one glance
- **FAIL** if over limit. Excess length increases spam risk and cognitive load.

### Problem 2: Links in Email 1
- Zero links in the first email. Ever.
- If company URL must be referenced: write as plain text (`imagine (dot) art` not a hyperlink)
- Calendar links, Loom links, landing pages — all blocked until a reply is received
- **FAIL** if any clickable link exists in Email 1.

### Problem 3: Multiple CTAs
- One email, one ask
- Common failures: "watch this Loom, check out our handbook, book a call, or reply if interested" in the same email
- CTAs should escalate progressively across the sequence (softer first, meeting later)
- **FAIL** if more than one ask per email.

### Problem 4: PLG Offer Underused
- If the product has a free tier or free trial, this should be the primary CTA for cold outreach
- "Reply yes and I'll send you the link" outperforms demo requests for PLG products
- Some people sign up without replying. Count them too
- **WARN** if product has PLG motion but sequence leads with a meeting request.

### Problem 5: Testing Volume Too Low
- Minimum 500–1,000 sends per variant before data is meaningful
- Anything below 500 sends is noise, not signal
- **FAIL** if drawing conclusions from under 500 sends per variant.

### Problem 6: ICP Size Mismatch
- Check: does the targeting match where actual customers/users come from?
- Common failure: targeting one company size when most real users are another
- Requires entirely different copy, offer, and social proof for each segment
- **WARN** if targeting segment doesn't match known user/customer distribution.

### Problem 7: Social Proof Wrong for the Buyer
- Enterprise names (large consumer brands) hurt conversion for SMB buyers — prospect self-excludes
- Named-but-unknown companies perform worse than generic outcome descriptions
- Best: "we helped a team like yours cut [X] by [Y]%" — everyone can self-identify
- Match proof exactly to vertical: SaaS proof for SaaS buyers, agency proof for agency buyers
- **FAIL** if using enterprise logos/names for SMB targeting, or named cases without vertical match.

### Problem 8: No Trigger-Based Signals
- Static lists only = talking to everyone at the same urgency level
- Signal layering improves relevance without changing copy
- Quick wins to layer: hiring signals (LinkedIn Jobs), ad spend (Ad Library), tech stack (BuiltWith), website visitors (RB2B)
- **WARN** if campaign uses only static database lists with no signal filtering.

---

## The 4-Lever Fix Sequence

When problems are found, fix in this exact order. Do not skip to personalization before fixing the offer and list.

### Lever 1: The Offer (highest leverage — fix first)
- Is the ask easy to say yes to RIGHT NOW?
- If not: shift from SQL (meeting request) to MQL (free resource, sample, trial)
- Reframe options:
  - **Chunk up**: stop describing the product, describe the business outcome ("helps law firms increase revenue" not "SEO agency")
  - **Chunk down**: get more specific about the one feature that's most compelling to cold traffic
  - **MQL pivot**: give away intelligence, sample output, or a report instead of asking for time
- Key insight: "Personalization has never saved a campaign with a weak offer. It only makes working campaigns better."

### Lever 2: List Segmentation (fix second)
- A smaller list with a tighter message outperforms a larger list with a generic message
- Segment until every person on the list shares a common, acute problem
- Segment variables: headcount range (2-person agency ≠ 50-person agency), industry sub-vertical, funding stage, hiring patterns, inbox type (Gmail vs. Outlook)

### Lever 3: Personalization (multiplier, not fix — third)
- Only add after levers 1 and 2 are producing positive responses
- Effective types: signal-based (new role, recent funding), Creative Ideas Campaign (3 constrained bullets), ICP variable (who their customers are)
- **Kill immediately**: generic AI first lines — "Hey, I saw you help [X type of customer]". It reads as automated. No personalization is better than fake personalization.

### Lever 4: Volume (scale last)
- Only increase sends after levers 1–3 are producing at the right ratio
- Sending more of the wrong thing is just a faster way to burn infrastructure

---

## Performance Benchmarks (contacts per positive reply)

| Tier | Range | Action |
|---|---|---|
| Excellent | < 150 | Scale immediately |
| Above Average | 150–400 | Scale, optimize at margins |
| Average | 450–800 | Find and fix one lever |
| Below Average | 800–1,200 | Offer or list problem — fix before scaling |
| Poor | > 1,200 | Stop sending, diagnose fully |

**Minimum volume for a valid read:** 500 sends per variant.

---

## Follow-Up Sequence Rules (by TAM size)

| TAM Size | Max Emails | Notes |
|---|---|---|
| > 1M contacts | 1 only | No follow-up; return with fresh campaign in 1–3 months |
| 50K–100K | 2 max | Flip value angle on email 2 (time → money, or money → risk) |
| < 50K | 3 max | Email 4+ produces near-zero incremental value |

If sending 2+ emails: lower the ask in email 2 (MQL, not SQL). Leave 3–5 days between emails.

---

## Output Format

For each campaign diagnosed, output:

```
CAMPAIGN DIAGNOSIS
==================
Problems Found: X of 8

[SEVERITY] Problem Name
- What's wrong: [specific detail from their copy/setup]
- Fix: [exact action to take]

4-Lever Priority:
1. [Lever with problem] → [specific fix]
2. [Next lever if applicable]

Recommended Next Action: [single most important thing to do first]

Benchmarks:
- Current ratio: [if metrics provided]
- Target: [appropriate tier based on their TAM/offer]
```

