# TAM Segmentation — How to Build and Prioritize Target Market Segments

---

## The 3-Level Segmentation Ladder

Always build and run campaigns in this order. Do not skip levels.

### Level 1: Broad (Firmographic Only)
Target: anyone in the ICP with a valid email
Filters: job title/department, company size range, industry category
No signal filtering, no intent data
Purpose: establish baseline reply rate, generate first positive responses to analyze

### Level 2: Segmented (Firmographic + Compound Targeting)
Add: industry sub-vertical, inbox type (Gmail vs. Outlook), more specific headcount range
Example: VP Marketing at a 20–50 employee SaaS company with Gmail inbox
Purpose: find which segment cluster responds best before adding signal cost

### Level 3: Signal-Enhanced (Firmographic + Compound + Intent Signal)
Add: 1–2 validated signals on top of Level 2 targeting
Only run Level 3 after retroactive analysis confirms which signals predict positive responses

---

## Compound Targeting Model

The strongest campaign segments combine three layers:

| Layer | Variables | Example |
|---|---|---|
| Seniority | C-suite, Director, VP, Founder, Head of | C-suite |
| Inbox type | Gmail, Outlook, Enterprise ESP | Gmail |
| Firmographic | Industry + headcount range | SaaS + 50–200 employees |

**Look at combinations.** Role, industry, size and mailbox provider together often tell you more than any one alone.

---

## Data Source Selection by ICP Type

| ICP Type | Primary Source | Secondary |
|---|---|---|
| B2B SaaS companies | Sassy DB | Arc → Apollo |
| General B2B | Arc | Apollo |
| Specific/niche ICP | Disco or Ocean.io (lookalike) | Apollo with filters |
| Local business | Google Maps scraper (zip code by zip) | |
| LinkedIn-defined roles | LinkedIn Sales Nav export | Prospeo for email |

### When to Use Lookalike Builders (Disco / Ocean.io)
Standard database filters (Apollo, Arc) use LinkedIn's self-reported industry categories, which are inaccurate for specific ICPs. Use lookalike builders when:
- ICP doesn't fit cleanly into one of LinkedIn's 30 industry categories
- You want to make ICP-specific callouts in copy ("I noticed you run content production in-house")
- You want to find more of your existing best customers

**Process:** Enter 3–5 known ideal customers as seed companies → add exclusion keywords to filter false positives → review output manually (not 100% accurate) → split test specific ICP callout vs. generic copy → let reply data determine winner

---

## TAM Size and Campaign Design

TAM size directly determines email sequence length and cadence strategy:

| TAM Size | Sequence Length | Cadence | Strategy |
|---|---|---|---|
| > 1M contacts | 1 email only | Every 60 days | Saturation; refresh copy every 3–6 months |
| 100K–1M | 1–2 emails | Every 60 days | Saturation + light signal filter |
| 50K–100K | 2 emails | Monthly | Segmented; test 10+ variants simultaneously |
| < 50K | 3 emails max | Monthly | High-signal targeting; personalization justified |
| < 5K | Fully personalized | Ongoing | ABM motion; research each account individually |

---

## Inbox Type as Segmentation Variable

**Always detect inbox type before campaign loading.** Use EmailGuard hostname lookup in Clay.

Route by inbox type:
| Inbox Type | Send From | Sequencer |
|---|---|---|
| Gmail | Gmail inboxes | Instantly or SAS Mail |
| Outlook / Microsoft 365 | Outlook inboxes | Smartlead |
| Enterprise (ProofPoint, Mcast, Barracuda) | Gmail via SAS Mail | SAS Mail |
| Custom SMTP | Gmail inboxes | Smartlead |

**Why this matters:** people behave differently by mailbox provider, and some products fit one better than the other.

---

## Retroactive Signal Discovery (Before Building Expensive Signal Workflows)

Don't guess which signals are predictive. Discover them from data:

1. Run Level 1 (broad) campaign until 20–30 positive responses are collected
2. Route all positive responders to a Clay table via Smartlead webhook
3. Run every signal hypothesis on that 20–30 person set
4. Run same checklist on negative responders for contrast
5. Signals common among positives and rare among negatives are worth testing
6. Build Level 3 campaigns only around validated signals


Signal hypotheses to test for any new ICP:
- Did they hire for a relevant role recently?
- Are they running ads (Google or LinkedIn)?
- What tech stack do they use? (BuiltWith)
- Do they have a relevant team member on staff? (people search)
- Did they raise funding recently?
- Did they recently post on LinkedIn about a relevant pain?
- What is their office/remote work setup?

