---
name: job-title-cleaner
description: "Cleans job titles in CSVs or lead lists with Azure OpenAI, one row per request, into short normalized outbound-friendly forms. Runs in parallel with a resumable JSONL cache, temperature 0, and strict JSON, and writes a new column instead of overwriting the source. Default deployment is gpt-4o. Use after ICP scoring and list cleanup, or on any title column. Trigger phrases: \"clean job titles\", \"normalize the title column\", \"shorten these job titles\", \"run the job title cleaner\""
---

# Job Title Cleaner

Use this skill when you need to clean job titles from CSVs or lead lists with Azure OpenAI, one row per request.

This skill is for:
- shortening titles into normalized outbound-friendly forms
- preserving one-title-per-request quality
- processing large lists in parallel with resumable cache

## When To Use

- cleaning `job_title`, `title`, or similar columns
- standardizing titles after ICP scoring and list cleanup
- running against any CSV by remapping the source column

## How To Run

Start with a small sample:

```bash
python3 skills/job-title-cleaner/scripts/clean_job_titles.py \
  --input /absolute/path/list.csv \
  --output /absolute/path/list.title-cleaned.csv \
  --title-column job_title \
  --sample 25
```

Full run:

```bash
python3 skills/job-title-cleaner/scripts/clean_job_titles.py \
  --input /absolute/path/list.csv \
  --output /absolute/path/list.title-cleaned.csv \
  --title-column job_title \
  --concurrency 40
```

## Defaults

- one row per request
- strict JSON output
- `temperature=0`
- incremental JSONL cache for resumability
- writes a new output column instead of overwriting the source field

## Required Env Vars

- `AZURE_OPENAI_API_KEY`
- `AZURE_OPENAI_ENDPOINT`
- optional: `AZURE_OPENAI_DEPLOYMENT_NAME`
- optional: `AZURE_OPENAI_API_VERSION` or `OPENAI_API_VERSION`

Default deployment is `gpt-4o`.

## Resources

- Prompt notes: [references/prompt.md](./references/prompt.md)
- Runner: [scripts/clean_job_titles.py](./scripts/clean_job_titles.py)
