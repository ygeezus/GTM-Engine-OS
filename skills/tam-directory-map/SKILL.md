---
name: tam-directory-map
description: "Map a whole market from public and trade directories instead of one database: government awards, licence rosters, associations and people search, with one global dedupe. Use for: map the TAM, find every company in a niche, directory sourcing, trades and regulated markets."
---
# Directory-First TAM

Databases under-count trades, clinics, manufacturers and other firms that do not live on LinkedIn. Directories were built to list them.

## Process
1. **Find the lists.** Licence boards, government awards, certification bodies, associations, trade show exhibitors, supplier directories.
2. **Reverse-search five known companies.** Any site that lists all five is a directory.
3. **Import** each roster with its source and date.
4. **Deduplicate** on domain, then phone, then name plus place.
5. **Resolve websites,** cheapest method first. Require evidence that the site belongs to the company.
6. **Extract and judge fit** in one pass.
7. **Find decision makers,** then verify.

The numbered scripts in `scripts/` follow this order. Run each with `--help`. `prompts/` holds the judging prompts. You supply a market file with your types, sources and size limits.

## Measure coverage
Take companies you know from a source you did **not** use. The share you already have is your coverage. Stop when a new source adds few new firms.

## Rules
- Check each site's terms and robots file. Pace requests.
- Keep public, business-level data. Avoid personal contact details that are not needed.
