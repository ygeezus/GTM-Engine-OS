# ICP Discovery Guide

How to build an Ideal Customer Profile from scratch with a new client. This is the foundation — everything downstream (lists, copy, campaigns) depends on getting this right.

---

## The 3 Discovery Inputs

| Input | Source | Priority |
|-------|--------|----------|
| Client interview | Kickoff call + follow-up | Highest — they know their customers |
| CRM data | Closed-won deals, pipeline | High — data doesn't lie |
| Market research | Blitz API, Exa, LinkedIn | Medium — fills gaps |

---

## Step 1: Client Interview Questions

Ask these in the kickoff call or a dedicated 30-min ICP session.

### Best Customers
1. Who are your 5 best customers right now? (Company names)
2. What made them buy? What was the trigger?
3. How long was the sales cycle?
4. What was the deal size?
5. Who was the decision maker? (Title, not name)
6. Who was the champion internally? (The person who pushed for it)

### Pain Points
7. What problem does your product solve for them?
8. What were they doing before you? (The status quo)
9. What happens if they do nothing? (Cost of inaction)
10. What's the #1 objection you hear in sales calls?

### Market
11. Who are your top 3 competitors?
12. Why do customers choose you over them?
13. What industries or company types are the worst fit? (Anti-ICP)
14. Is there a company size range that works best? (Sweet spot)
15. Geographic focus or restrictions?

### Signals
16. What events make a company suddenly need your product? (Hiring, funding, growth, tech change, compliance, leadership change)
17. What tech stack indicates they're a fit?
18. What job titles should we target? (Decision maker vs influencer vs user)

---

## Step 2: CRM Analysis (If Available)

Pull from client's CRM. Ask for CSV export if you can't get direct access.

### What to Analyze
- **Closed-won deals (last 12 months):**
  - Company size distribution (employee count)
  - Industry breakdown
  - Deal size distribution
  - Sales cycle length
  - Source/channel that originated the deal
  - Decision maker titles

- **Closed-lost deals:**
  - Why did they lose? (Common reasons)
  - Were they the wrong ICP or right ICP with wrong timing?

- **Pipeline deals:**
  - What's in motion now? Same patterns as closed-won?

### What to Look For
- Clusters: Do most wins come from a few industries?
- Title patterns: Is it always the VP? The founder? The ops person?
- Size patterns: Is there a sweet spot (e.g., 50-200 employees)?
- Trigger patterns: Did most wins happen after a specific event?

---

## Step 3: Market Validation

Use our tools to validate and size each segment.

### Blitz API Company Search
For each segment, run a company search to validate TAM:
```
POST /v2/search/companies
{
  "filters": {
    "industries": ["target_industry"],
    "employee_count_ranges": ["11-50", "51-200"],
    "countries": ["US"]
  }
}
```
- Need >5,000 companies per segment for a viable campaign
- If under 5,000, broaden criteria or merge segments

### Exa API Research
Use Exa to find companies matching specific criteria:
```python
exa.search("companies that [specific criteria]", category="company", num_results=25)
```
Good for:
- Finding companies with specific characteristics not in standard filters
- Validating niche segments
- Discovering adjacent segments

### LinkedIn Sales Navigator (Manual)
- Build saved searches matching each segment
- Check result counts (need 1,000+ results minimum)
- Use sliced bread method for 1,000+ cap: batch by date/geo

---

## Step 4: Build ICP Document

### Template

```markdown
# ICP Definition — [Client Name]

Date: YYYY-MM-DD

## Segment 1: [Name] (Priority: HIGH)

**Firmographics:**
- Industry: [specific industries]
- Employee count: [range]
- Revenue: [range if known]
- Geography: [countries/regions]
- Funding stage: [if relevant]

**Persona (Decision Maker):**
- Titles: [list 3-5 titles]
- Department: [sales, marketing, ops, etc.]
- Seniority: [VP, Director, Manager, C-suite]

**Pain Points:**
1. [Primary pain — the thing that makes them buy]
2. [Secondary pain]
3. [Tertiary pain]

**Triggers (When to Reach Out):**
- [Signal 1: e.g., "Hiring for SDR roles"]
- [Signal 2: e.g., "Recently funded"]
- [Signal 3: e.g., "Using competitor tool X"]

**Anti-Signals (When NOT to Reach Out):**
- [e.g., "Already using our competitor with 2+ year contract"]
- [e.g., "Under 10 employees — too small"]

**Estimated TAM:** [X,XXX companies from Blitz API search]

**Messaging Angle:**
- Lead with: [the problem framing]
- Value prop: [what we help them achieve]
- Proof: [case study or metric to reference]

## Segment 2: [Name] (Priority: MEDIUM)
[Same structure]

## Segment 3: [Name] (Priority: LOW)
[Same structure]

## Anti-ICP (Do Not Target)
- [Company types that are bad fits and why]
```

---

## Step 5: Client Approval

- [ ] Present ICP document to client
- [ ] Walk through each segment: "Does this match your best customers?"
- [ ] Get explicit sign-off on segments, titles, and pain points
- [ ] Adjust based on their feedback (they know their market better than data)
- [ ] Lock ICP — don't change mid-campaign unless data forces it

---

## Common Mistakes

1. **Too broad:** "All companies with 50+ employees" — needs industry + pain focus
2. **Too narrow:** TAM under 5,000 — can't sustain a campaign
3. **Wrong title:** Targeting the user when the buyer is the VP
4. **Ignoring anti-ICP:** Not excluding bad-fit companies wastes sends
5. **Skipping CRM data:** Client intuition + data together > either alone
6. **One segment only:** Always have 2-3 segments to test and compare
