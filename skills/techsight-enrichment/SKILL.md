---
name: techsight-enrichment
description: "Add a technology column to an account list by scanning each website, resumably, then join the result to every stage of a pipeline. Use for: tech stack, what tools do they use, technographic enrichment."
---
# Tech Stack Enrichment

Uses the open-source [techsight-cli](https://github.com/LeadGrowGTM/techsight-cli). The scripts add resume and joins.

```bash
S=skills/techsight-enrichment/scripts
python3 $S/build_universe_input.py --help        # unique domains from a folder of CSVs
python3 $S/techsight_enrich_resumable.py --help  # scan with a checkpoint
python3 $S/techsight_join.py --help              # join results back to each CSV
```

## Read results with care
- A scan sees the public site only. Internal tools do not appear.
- "Not detected" is not "does not use".
- A CDN or tag manager is weak evidence. A login page on a vendor domain is strong evidence.
- Store `scanned_at`. Rescan before you use the result in copy.
