---
name: tam-map
description: Build a segmented, SMTP-verified, campaign-ready TAM from an ICP description. One command, end-to-end pipeline.
---

# /tam-map — TAM Building Skill

Turns an ICP description (e.g., "roofing contractors in TX, 5-50 employees") into a segmented, SMTP-verified, campaign-ready contact list. Composes AI Ark, Discolike, Spider.cloud, IcyPeas, BlitzAPI, Prospeo, and MillionVerifier into a single command.

---

## When to use

User asks to:
- "Build a TAM for {vertical + geo + size}"
- "Scrape companies matching {ICP}"
- "Pull a list of {vertical} with verified emails"
- Invokes `/tam-map`

Don't use when:
- User wants a single-company enrichment (use a direct API call)
- User already has a list and just needs verification (jump to step 7)
- User wants to buy a list (refuse — build, don't buy)

---

## Workflow

### Step 1: Scope the ICP

Ask the user (or infer from the prompt) to lock:
- **Industry verticals** (primary + adjacent)
- **Geography** (country, region, ZIP bands)
- **Size band** (employee count, revenue)
- **Tech/intent signals** (if relevant)
- **Exclusions** (franchises? publicly traded? existing customers?)

Resolve the ICP into a structured JSON block saved to `./output/{slug}/icp.json`.

### Step 2: Discover companies

Run three discovery engines in parallel:

```bash
# AI Ark — firmographic company discovery
python scripts/aiark_client.py --icp ./output/{slug}/icp.json > ./output/{slug}/aiark.jsonl

# Discolike — lookalike + natural-language expansion
python scripts/discolike_client.py --icp ./output/{slug}/icp.json > ./output/{slug}/discolike.jsonl

# IcyPeas — keyword-based company search
python scripts/icypeas_client.py --icp ./output/{slug}/icp.json > ./output/{slug}/icypeas.jsonl
```

Dedupe by domain. Save merged set to `./output/{slug}/companies.jsonl`.

### Step 3: Crawl websites for signals

Use Spider.cloud MCP to crawl each company website. Extract:
- Tech stack (inferred from HTML/headers)
- Content signals (mentions of pain points, expansion, hiring)
- Locations / phone / contact page

```bash
python scripts/spider_crawl.py --in ./output/{slug}/companies.jsonl --out ./output/{slug}/crawled.jsonl
```

### Step 4: Enrich owners

BlitzAPI → Prospeo waterfall:
1. BlitzAPI owner discovery (unlimited credits, 5 req/s serialized)
2. Prospeo fallback for LinkedIn-sourced profiles (32% email hit, 63% mobile hit)

```bash
python scripts/enrich_waterfall.py --in ./output/{slug}/crawled.jsonl --out ./output/{slug}/enriched.jsonl
```

### Step 5: Verify SMTP

MillionVerifier (160 req/sec). Keep codes 1 (valid) + 2 (catch-all, but route separately).

```bash
python scripts/verify_smtp.py --in ./output/{slug}/enriched.jsonl --out ./output/{slug}/verified.jsonl
```

### Step 6: Score fit + segment

Claude Haiku classifies each record into tier A/B/C based on ICP match strength. Isolates catch-all into its own segment.

```bash
python scripts/tier_and_segment.py --in ./output/{slug}/verified.jsonl --out-dir ./output/{slug}/segments/
```

### Step 7: Export campaign-ready CSVs

```bash
# Output structure:
./output/{slug}/
├── tier-a.csv          # High-fit, valid email
├── tier-b.csv          # Medium-fit, valid email
├── tier-c.csv          # Lower-fit, valid email (cold warmup)
├── catch-all.csv       # Catch-all domains, isolate into separate campaigns
└── report.md           # Full audit: counts per step, drop reasons, next actions
```

---

## MCP servers required

From `.mcp.json`:
- `spider` — Spider.cloud (native MCP)
- `aiark` — wrapper around ai-ark.com API
- `discolike` — wrapper around api.discolike.com

See repo `scripts/*-mcp.js` for wrapper implementations.

---

## Environment

Required keys in `.env`:
```
ANTHROPIC_API_KEY=
AIARK_API_KEY=
DISCOLIKE_API_KEY=
SPIDER_API_KEY=
ICYPEAS_API_KEY=
BLITZAPI_KEY=
PROSPEO_API_KEY=
MILLIONVERIFIER_API_KEY=
```

---

## Output conventions

All runs write to `./output/{slug}/` where `{slug}` is a kebab-case version of the user's ICP prompt. Incremental saves — if the run is interrupted, resume from the last completed step.

---

## Self-check before completion

1. Every step wrote a JSONL file (audit the run)
2. `catch-all.csv` is SEPARATE from `tier-a/b/c.csv` (catch-all isolation is non-negotiable)
3. `report.md` has counts for every transformation step (input count → output count → drop reasons)
4. Open-rate tracking is OFF in downstream campaign config (privacy + false signal)
5. No contacts with free-email providers (gmail, yahoo, etc.) in the B2B output

---

## Example invocations

```bash
# Basic
claude /tam-map "HVAC contractors in FL, 10-100 employees"

# With exclusions
claude /tam-map "SaaS companies selling to dentists, 20-200 employees, exclude franchises"

# With specific signals
claude /tam-map "Ecommerce brands on Shopify Plus, $5M-$50M revenue, US-only"
```

---

*Skill by [Adam Abdur-Rahman / RevGrowth](https://github.com/Revgrowth1/tam-map). MIT License, copyright 2026. Edited to work in this repo.*
