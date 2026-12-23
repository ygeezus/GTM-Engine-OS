---
name: competitor-research
description: "Runs Exa-powered research on a competitor product and saves a structured {competitor_slug}_research.json profile (what they do, target customer, key features, positioning, pricing tier). Use before writing copy against a competitor, or when a competitor ships major changes. Requires EXA_API_KEY_1 or EXA_API_KEY_2. Trigger phrases: \"research this competitor\", \"competitor research\", \"profile [competitor]\", \"what does [competitor] do\""
---

# Competitor Research

Exa-powered deep research on a competitor product. Produces a structured JSON profile that shows what a competitor does, who they serve, and how our product differentiates.

## When To Use

- Any time you need to understand a competitor's positioning, features, or target customer before writing copy
- Re-run whenever a competitor ships major changes or you're targeting a new competitor

## What It Produces

A `{competitor_slug}_research.json` file saved to the output directory:

```json
{
  "name": "Example Co",
  "domain": "example.com",
  "description": "...",
  "what_they_do": "...",
  "target_customer": "...",
  "key_features": ["...", "..."],
  "positioning": "...",
  "pricing_tier": "...",
  "raw_exa_results": [...]
}
```

## How To Run

```bash
python3 skills/competitor-research/scripts/competitor_research.py \
  --domain example.com \
  --name "Example Co" \
  --output /path/to/output/dir
```

Optional flags:
- `--num-results 5` — number of Exa results to fetch (default: 5)
- `--overwrite` — re-fetch even if JSON already exists

## Required Env Vars

- `EXA_API_KEY_1` or `EXA_API_KEY_2`

## Output Location

By default saves to the same directory the script is run from. Pass `--output /path/to/dir` to control location.

Hand the profile to `/competitive-battlecard`. Treat the public claims as claims, not facts.
