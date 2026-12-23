---
name: youtube-intelligence
description: Scrape YouTube channel transcripts and extract them into structured GTM intelligence documents (infrastructure, campaign playbooks as SOPs, scaling workflows). Full pipeline from channel URL to OS knowledge base.
---

# GTM YouTube Intelligence Extractor

Extract transcripts from a channel and convert them into categorized knowledge documents that live in the GTM Engineering OS. Used to add operator intelligence from thought leaders, competitors, and practitioners.

## When to Use

- Adding a new GTM operator's channel to the knowledge base
- Keeping existing channel intelligence current (re-run with recent date filter)
- Competitive intelligence from a competitor's YouTube channel
- Extracting client-specific case studies and playbooks from an operator's channel

## What You Need

1. YouTube channel URL(s) — e.g., `https://www.youtube.com/@ChannelName/videos`
2. Date range — how far back to scrape (default: last 8 months)
3. APIFY_API_KEY in `.env` file at `.env`

---

## Step 1: Scrape Transcripts

Use any transcript tool or an Apify actor, or `/youtube-transcript` for one video. Set a date cutoff and a video cap before you run it.

### What the run should do:
1. Run `streamers~youtube-scraper` Apify actor to get video list from channel
2. Filter videos to the specified date range
3. Run `pintostudio~youtube-transcript-scraper` for each video
4. Extract transcript text from `data[]` array in API response
5. Save as `.md` files to `transcripts/[channel-name]/YYYY-MM-DD_video-title.md`

### Output location:
`transcripts/[channel-name]/`

### Cost:
- Check the current price per transcript and set a limit before a large run

---

## Step 2: Run Analysis Agent

After transcripts are saved, launch an analysis agent to extract and categorize the intelligence.

### Standard analysis prompt structure:

The agent should:
1. Read ALL transcript files for the channel
2. Read 3–5 existing OS context files for context (to avoid duplicating already-documented content)
3. Create the following output documents:

**Infrastructure document** (`knowledge/[channel-name]-infrastructure.md`):
- Domain/mailbox setup, ESP selection, deliverability rules, technical stack
- Flag explicitly anything DIFFERENT from or CONTRADICTING existing documented approaches

**Campaign Playbook** (`knowledge/[channel-name]-campaign-playbook.md`):
- Every specific campaign described — as full SOPs
- SOP format: Overview → Prerequisites → Step-by-Step Process → Expected Output → Quality Checks → Troubleshooting
- Include verbatim prompts, copy, and specific numbers where given

**Scaling Workflows** (`knowledge/[relevant-name].md`):
- Any systems, automation, or at-scale processes described
- Also as SOPs

**Update case-studies.md** (`knowledge/case-studies.md`):
- Append a new section for this channel's documented case studies

### SOP quality standard (critical):
All campaign and workflow content must be written as step-by-step guides a new team member could follow — not bullet summaries. Each step must name: the exact tool, the specific action, the input, and the expected output of that step.

---

## Step 3: Update OS Routing

After analysis is complete, update AGENTS.md with routing for the new channel:

```
**When working on [topic covered by this channel]** → reference:
- knowledge/[channel-name]-campaign-playbook.md
- knowledge/[new scaling workflows]
```

---

## Troubleshooting

**Transcript returns "No transcript available":**
- Video likely has auto-captions disabled
- Try the `starvibe~youtube-video-transcript` or `CTQcdDtqW5dvELvur` actor as alternatives
- Fetch the stored run again before you pay for a new one

**502 errors during transcript extraction:**
- Transient Apify error. Retry the failed videos

**Channel scraper returns 0 videos:**
- Check the channel URL format — use `/videos` suffix
- Verify channel exists and is public
- Try increasing `maxResults` parameter

**API key not found:**
```bash
export $(grep APIFY_API_KEY .env | xargs)
```
Run this before any Python script — the scripts read from `APIFY_API_KEY` environment variable.

