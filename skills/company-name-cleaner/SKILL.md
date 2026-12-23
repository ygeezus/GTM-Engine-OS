---
name: company-name-cleaner
description: "Clean company names so they read naturally in a sentence, and never invent a word. Use for: clean company names, remove Inc and LLC, fix the company column."
---
# Company Name Cleaner

Target: the name an employee would say out loud. "AMTC TECH GROUP LLC" becomes "AMTC Tech Group".

```bash
python3 skills/company-name-cleaner/scripts/casual_names.py --input in.csv --output out.csv \
  --name-col company --domain-col domain --about-col about --cache cache.jsonl --sample 25
```
Needs `httpx` and an AWS Bedrock bearer token (`AWS_BEARER_TOKEN_BEDROCK`). Remove `--sample` for the full run.

## How it works
- One model call per name, temperature 0, JSON output. The prompt is `prompts/company_name_v2.md`.
- The domain shows which words belong to the brand.
- Code rejects placeholders and any answer with a word that is not in the name or domain.
- The original column stays. A rerun with the same cache skips finished rows.

## Rules
- Test on names that are not in the prompt's examples. Fix the prompt, not the output.
- A company name is never a website. Remove a trailing `.com`.
- Never change a name to pass a spam filter.

---

*Includes work by [GrowthEngineX (part of the prompt)](https://github.com/growthenginenowoslawski/coldoutboundskills). MIT License, copyright 2026.*
