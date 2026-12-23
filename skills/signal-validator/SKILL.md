---
name: signal-validator
description: Recommend which signals to run for a campaign, validate signals from positive responder data, and build the Clay/Apify setup for confirmed signals. Prevents wasting money on signal enrichment that doesn't move the needle.
---

# GTM Signal Validator

> **Data rule:** archive every raw provider response and keep every field.

Two modes: (1) recommend which signals to test for a given ICP before building anything, and (2) analyze positive responder data to discover which signals are actually predictive.

## When to Use

- Starting a new campaign and deciding which signals to layer in
- A campaign is working and you want to improve it with signal targeting
- You have 20+ positive responses and want to know what they have in common
- Evaluating whether to invest in expensive signal enrichment (BuiltWith, Predict Leads, etc.)

## What to Ask For

**For signal recommendation:** ICP definition (job titles, company size, industry), product/service being offered, current campaign type (broad cold vs. signal-based), budget for enrichment

**For signal validation:** List of positive responders (name, company, title) OR description of patterns noticed, current signal hypotheses to test

---

## The 3-Level Campaign Ladder

Always run levels in order. Do not skip to Level 3 before Level 1 is generating data.

### Level 1: Broad (start here)
- Target: anyone in the TAM who fits ICP + has a valid email
- No signal filtering
- Purpose: establish baseline, generate positive responses to analyze
- Don't read too much into Level 1 performance — it's your control group

### Level 2: Segmented
- Add firmographic layers: industry vertical, headcount range, job title/department
- No intent signals yet — just tighter targeting
- Purpose: find the segment with the best baseline before adding signal cost

### Level 3: Signal (only after Levels 1 and 2 are generating data)
- Add 1–2 high-confidence signals to proven Level 2 segments
- Don't run 10 signals simultaneously — test 1–2 at a time
- Purpose: amplify what already works

---

## Signal Taxonomy (5 Types)

### Type 1: Firmographic (Always Present, Low Cost)
Data that doesn't change often. Use for targeting, not timing.
- Industry, employee headcount, revenue range, geography, funding stage, business type (B2B/B2C)
- **When to use:** All campaigns — baseline ICP filter

### Type 2: Behavioral / Temporal (Point-in-Time, Medium Cost)
Observable actions at a specific time indicating readiness.
- New hire in a specific role, recently posted a job listing, recently raised funding
- Recently published content about a relevant topic, recently opened/expanded a location
- Recently posted on LinkedIn about a challenge
- **When to use:** After firmographic baseline validated

### Type 3: Intent / Technology (Inferred Readiness, Variable Cost)
Data suggesting active consideration of buying in your category.
- Installed competitor technology (BuiltWith/Wappalyzer)
- Technology gap: missing a tool their competitors have
- Job posting that mentions a specific tool
- Visiting your website (RB2B/Clearbit)
- **When to use:** After behavioral signals validated; high quality but harder to scale

### Type 4: Organizational Structure (Calculated, High Specificity)
Internal company configuration that makes them better or worse fit.
- Presence of a Sales Ops person (often more predictive than AE:SDR ratio)
- Headcount by department (via LinkedIn data)
- CEO with no prior CEO experience vs. serial founder
- Designer on staff vs. marketing manager doing design
- **When to use:** For highly specific offers where internal team structure is a major fit signal. Often discovered via retroactive analysis.

### Type 5: Content / Review (Real-Time, Low Competition)
Publicly visible content indicating a current problem.
- Negative Google reviews in your category
- Glassdoor complaints about a specific issue you solve
- Blog post about a challenge your product addresses
- LinkedIn post about a pain point you solve
- **When to use:** Low competition, high relevance — most people don't monitor for these

---

## The Retroactive Signal Discovery Process

**The core insight:** Don't pay to enrich your full TAM with expensive signals before you know which signals are predictive. Run broad first, collect 20–30 positive responders, then enrich only those 20–30 retroactively.

**Why this works:** you research a small group that already said yes, instead of paying to research the whole market.

### Step-by-Step

**Step 1: Set up positive-response webhook**
Configure Smartlead/Instantly to send positive reply data to a Clay table via webhook.
Data to capture: first name, last name, company, title, company domain, email.

**Step 2: Build signal hypothesis checklist in Clay**
Create columns for every signal you want to test:
- Did they post on LinkedIn in the last 7 days? (Claygent)
- Did they install new tech recently? (BuiltWith)
- Did they raise money recently? (Predict Leads or Claygent)
- Do they have a Sales Ops person? (people search)
- Do they have a designer on staff? (people search)
- What's their AE:SDR ratio? (Prospeo/Blitz API headcount)
- Are they running ads? (Meta/Google Ad Library)
- Did they recently hire for a relevant role? (LinkedIn Jobs check)

**Step 3: Run same checklist on negative responders**
Also route negative responses to a separate table with the same signal checklist.
This is critical — a trait that is just as common among people who said no is NOT a signal. It's just a common company trait.

**Step 4: Use Parallel.ai for unstructured research**
For signals that require company-level research (news, tech stack changes, org structure): Parallel.ai task APIsuits deeper research. Much more detailed than Claygent for complex queries.

**Step 5: Analyze patterns at 20–30 positive responses**
Look for signals that:
- Are common among positive responders AND
- Are meaningfully less common in negative responders

Example discovery: "I thought the AE:SDR ratio was the signal, but it turned out to be the presence of a Sales Ops person — that had much more to do with who responded positively."

**Step 6: Graduate validated signals into targeted Level 3 campaigns**
Once you have 3–5 validated signals, build a new campaign specifically targeting people where those signals are true. Now you're running targeted signal campaigns grounded in data.

---

## Signal Combination Logic

### AND Logic (more precise, smaller list)
Use when: both signals are cheap to obtain AND your TAM is large enough to afford the filtering
Example: `running LinkedIn ads` AND `hiring a designer` AND `50–200 employees`
Result: smaller list, higher conversion rate

### OR Logic (larger list, more volume)
Use when: signals are expensive to obtain OR TAM is small
Example: `recently raised funding` OR `new VP Marketing hire` OR `hiring for creative role`
Result: larger list, moderate signal lift

**Rule:** Never combine more than 3 signals with AND logic — the list becomes too small to test efficiently.

---

## Output Format

```
SIGNAL VALIDATION REPORT
========================
ICP: [description]
Current campaign level: [1/2/3]
Positive responders analyzed: [N]

VALIDATED SIGNALS (common in positives, rare in negatives):
1. [Signal name] — seen in [X] of [N] positives and [Y] of [M] negatives
   → Clay setup: [specific column/prompt/tool]

UNVALIDATED SIGNALS (inconclusive or not predictive):
- [Signal] — appears in both positive and negative at similar rates

RECOMMENDED NEXT CAMPAIGN:
Level [N] targeting: [description]
Signals to layer: [1-2 validated signals]
Estimated list size: [N contacts]
```

