# Client Onboarding — Week 1-2

Step-by-step process from signed contract to first campaign launch.

---

## Day 1-2: Kickoff and Access

### Kickoff Call Agenda (45-60 min)
- [ ] Introductions and communication preferences (Slack? Email? Loom?)
- [ ] Confirm service tier and deliverables
- [ ] Walk through timeline: Week 1 = ICP + infrastructure, Week 2 = list building + copy, Week 3 = launch
- [ ] Identify their #1 goal (meetings booked? pipeline? brand awareness?)
- [ ] Identify their dream customer (who was the last deal they closed and loved?)
- [ ] Get access to their CRM (view access minimum)
- [ ] Get access to their calendar tool (for meeting booking flow)
- [ ] Identify who on their team books meetings / handles replies

### Access Checklist
- [ ] CRM access (HubSpot, Salesforce, Attio, etc.)
- [ ] Calendar link or booking page URL
- [ ] Brand guidelines / tone of voice doc (if they have one)
- [ ] Any existing lead lists or customer lists (CSV export)
- [ ] Their website URL and key product/service pages
- [ ] LinkedIn company page URL
- [ ] Competitors they track (3-5 names)
- [ ] Any past cold email campaigns (what worked, what didn't)

**Output:** Kickoff notes doc saved to client folder

---

## Day 2-3: ICP Discovery

Run the full ICP discovery process. See [icp-discovery-guide.md](icp-discovery-guide.md).

### Quick Version
- [ ] Interview client: who are your best 5 customers and why?
- [ ] Pull closed-won data from CRM (if available)
- [ ] Identify top 3 segments by fit + revenue potential
- [ ] Define firmographic criteria per segment (industry, size, geography, titles)
- [ ] Define pain points per segment (what problem does your product solve for them?)
- [ ] Validate TAM size using Blitz API company search (need >5,000 companies minimum)
- [ ] Build ICP scoring model (0-100 based on firmographics + signals)

**Output:** ICP definition document with 3 prioritized segments

---

## Day 3-5: Infrastructure Setup

### Email Infrastructure
- [ ] Audit existing sending domains (if any)
- [ ] Set up new domains if needed (see `knowledge/domain-strategy.md`)
  - Minimum 3 domains per campaign
  - .com preferred (.info decays faster)
  - DMARC, SPF, DKIM configured on all
- [ ] Set up inboxes (Google Workspace or Microsoft 365 only — no SMTPs)
  - 2-3 inboxes per domain
  - Professional names matching client's team
- [ ] Connect inboxes to PlusVibe
- [ ] Start warmup (minimum 14 days before sending)
  - Enable warmup via PlusVibe
  - Target: 40+ emails/day warmup volume

### PlusVibe Campaign Setup
- [ ] Create workspace for client
- [ ] Add all email accounts
- [ ] Set sending schedule (Mon-Fri, 8am-5pm client's timezone)
- [ ] Set daily send limits (30-50/day per inbox to start)
- [ ] Configure reply tracking

**Output:** Infrastructure ready, warmup running

---

## Day 5-7: List Building

### Process
- [ ] Build search queries from ICP criteria
- [ ] Source leads using appropriate tool:
  - SaaS targets: Sassy DB first, then Arc, then Apollo
  - General B2B: Arc first, then Apollo
  - Specific ICP: Disco / Ocean.io for lookalikes
  - Local business: Google Maps scraper (Apify) by zip code
  - Apollo: ALWAYS build lists in UI and export CSV — never use API credits
- [ ] Run Blitz API enrichment:
  - Company enrichment (firmographics, employee count, industry)
  - Contact enrichment (email, LinkedIn, title validation)
  - Email verification (Blitz handles this natively)
- [ ] Score leads against ICP model
- [ ] Segment into campaigns (by segment, by signal, by persona)
- [ ] Target: 1,000-3,000 verified contacts for launch

**Output:** Clean, enriched, scored lead list ready for copy

---

## Day 7-10: Copy Development

### Process
- [ ] Review client's value prop and differentiators
- [ ] Select 2-3 templates from template database (`skills/cold-email-sequence/SKILL.md`)
- [ ] Write Email 1 variants (3-5 versions to test)
  - Gmail variant: under 75 words
  - Outlook variant: under 55 words
  - Each must provide value, not just ask questions
  - No links in any email
  - No direct signal references in copy
  - Lowercase subject lines, 2-5 words
  - One CTA per email
- [ ] Write Email 2 (follow-up angle — social proof or new value)
- [ ] Write Email 3 (soft breakup or permission close)
- [ ] Run all copy through `/spam-guard`
- [ ] Present copy to client for review and approval
- [ ] Apply spintax after approval (pre-resolve in Python, not LLM)

**Output:** Approved 3-email sequence with spintax, ready to load

---

## Day 10-14: Launch Prep and Go-Live

### Pre-Launch QA
- [ ] Verify warmup has run 14+ days
- [ ] Check inbox health via PlusVibe health check
- [ ] Load leads into PlusVibe campaign (batch of 200-500 first)
- [ ] Set campaign schedule
- [ ] Send 10 test emails to internal addresses — check:
  - Personalization tokens rendering correctly
  - No broken variables
  - Formatting looks clean in Gmail AND Outlook
  - No spam folder placement
- [ ] Get final client sign-off

### Launch
- [ ] Start with 200-500 leads in first batch
- [ ] Monitor first 48 hours closely:
  - Bounces, which should stay close to none
  - Replies. Agree that the first campaign sets the baseline
  - Spam complaints (must be 0)
- [ ] If healthy after 48h, scale to full send volume
- [ ] Schedule weekly check-in with client

**Output:** Campaign live, monitoring in place

---

## Handoff to Ongoing Management

After launch, transition to [ongoing-management.md](ongoing-management.md) rhythm.

Key handoff items:
- [ ] Client added to weekly reporting cadence
- [ ] Reply management process established (who handles replies?)
- [ ] Escalation path defined (positive reply → who books the meeting?)
- [ ] First optimization review scheduled (Day 7 post-launch)
