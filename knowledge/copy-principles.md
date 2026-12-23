# Cold Email Copy Principles — Consolidated Rules

Working rules for outreach messages. Test them with your own audience.

---

## The Foundational Rule

**The offer is everything.** The best copy in the world with a bad offer gets no results. The worst copy with a great offer still works. Diagnose the offer before touching copy.

---

## Length

- **Gmail recipients:** under 75 words
- **Outlook recipients:** under 55 words; test single-sentence variant for enterprise executives (mobile readers)
- **Length:** short enough to read in one glance, long enough to make sense
- **Rule:** Count every word including subject line. If over limit, cut.

---

## Links

- **No links in Email 1. Ever.**
- If URL must be referenced: write as plain text — `imagine (dot) art`, not a hyperlink
- Calendar links, Loom links, landing pages — all blocked until a reply is received
- Links in Email 1 are the single biggest deliverability risk in cold outreach

---

## CTAs

- **One email, one ask.** No Loom + calendar + reply options in the same email.
- **Best-performing CTA format:** "Would it be useful?" (Jordan Crawford framework) — consistently outperforms "Do you want to book a meeting?"
- **PLG CTA:** "Reply yes and I'll send you the link" — every person who replies gets the link; silent conversions happen without a reply
- Escalate CTAs progressively across the sequence — softer first, meeting request later

---

## Subject Lines

- **Least impressive wins.** The more sales-y the subject line, the worse it performs.
- **Best correlation with excellent results:** first name in subject line
- **Second best:** mixed case (First letter capital, rest lowercase)
- **Some positive correlation:** company name in subject line (against conventional wisdom)
- **Avoid:** all caps, excessive punctuation, spammy words, long subject lines
- Keep it plain, lowercase, conversational — nothing that triggers "this is a marketing email" pattern recognition

---

## The PS line

Adding a PS line with a different value proposition than the email body can give a second reason to answer. Test it.

**Structure:** If email body pitches saving time → PS pitches saving money or reducing risk.
Every offer reduces to: save time / save money / make money / reduce risk / raise status. Use a different frame.

**Example:**
> P.S. — If that's not the right angle, we also help teams cut contractor spend by removing the need for ad hoc design requests.

---

## Personalization

### Kill Generic AI First Lines Immediately
Generic AI personalization — "Hey, I saw you help [X type of customer]" or "I noticed you work in [industry]" — reads as automated. No personalization is better than fake personalization.

The pattern is burned into spam filters and recognized by recipients as mass automation. Never use.

### What Actually Works
**ICP variable (inferred knowledge):** Use AI to research who the prospect's customers are, then insert that naturally:
> "We built a tool that lets you know when [sales managers, business managers, and bakers] are on your site."

This shows understanding without feeling stalky.

**Creative Ideas Campaign:** 3 constrained AI bullets specific to this company's actual workflow. Constraints prevent hallucination. All context in system prompt (triggers cached input discount).

**Colleague name drop (incremental lift):** Mention a relevant colleague in intro or PS. Size-based routing: CEO if <50 employees, Director if 50–200, VP if 200+. **Always clean the colleague's first name — strip emojis and special characters from LinkedIn.**

**Time-context variable:** For time-saving products — "This saves most people an hour a day, so that would leave you more time for [AI-generated role-specific activity]."

### When NOT to Personalize
- If the campaign doesn't yet produce positive replies without personalization → fix the offer first, then add personalization as a multiplier
- If personalization test shows no lift → drop it, save the cost
- If copy is in a vertical where clean, simple emails outperform personalized ones

---

## Copy Style

**Short and punchy (default):** Direct, conversational, no marketing language.
> "Sales is: 'Yo, what's up Joe? We're going to have some bombass pizza tonight. Do you want to come?' Marketing is describing the dinner in elaborate detail."

**When to use storytelling/fluffy copy instead:** HR buyers, IT buyers, interior design — these ICPs respond poorly to hard sales copy. Test to confirm for each ICP.

**Write like a text to a friend, not a press release.** If it sounds like it came from a marketing department, rewrite it.

---

## Social Proof

- **Named enterprise logos** (large consumer brands) **hurt** conversion for SMB buyers — prospect self-excludes ("I'm not them")
- **Named-but-unknown companies** perform no better than no social proof
- **Best:** Generic outcome descriptions — "We helped a team like yours stop losing leads at handoff" — everyone can self-identify
- **When using named proof:** Match vertical exactly. SaaS proof for SaaS buyers. Agency proof for agencies. Never cross-use.

---

## Spintax

- Optimal: 3–5 spintax variants
- Over 15 different spintax variables → hurts performance
- Pre-resolve spintax in Python before sending — LLMs and sequencers always pick the first option

---

## Follow-Up Rules

| TAM Size | Max Emails | Notes |
|---|---|---|
| > 1M contacts | 1 only | Return with fresh campaign in 1–3 months |
| 50K–100K | 2 max | Flip value angle on email 2 |
| < 50K | 3 max | Email 4+ near-zero incremental value |

**If sending email 2:** Lower the ask (MQL, not SQL). Flip the value angle (time → money, or money → risk). 3–5 days between emails.

---

## Spam Trigger Words

- `AI` (capital A, capital I) — confirmed spam trigger; use `Ai` instead
- `Free` in subject line — flagged in many filters
- `Guaranteed`, `No obligation`, `Risk-free` — commercial email triggers
- All-caps words anywhere in body or subject
