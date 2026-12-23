---
name: company-icp-classifier
description: "Decide whether each company really fits a target, using company data and website evidence, with quotes and an explicit unclear verdict. Use for: classify these companies, is this really SaaS, qualify these accounts, website ICP check."
---

# Company ICP Classifier

> **Data rule:** archive every raw provider response before you parse it, and keep every field the provider
> returned. A field you drop today costs a second paid lookup later.

Answer one question for every company on a list: **is this company really the kind of
company this campaign targets?** Two sources of evidence go into every call:

1. **Company data (primary)** — the fields already on the lead list, usually from company data provider
   (industry, headcount, description, specialties, HQ — pulled from the company's LinkedIn
   page). The cleaner, more accurate source. **It wins every conflict.**
2. **Website text (secondary)** — our scrape of the company's own site. It corroborates the
   company data and adds depth: specific services, practice areas, pricing model, how
   central a specialty is.

Every prompt says so plainly: *"Based on this company data from company data provider (primary) and this
website text (secondary), classify this company."*

**One source is better than none; two sources are better than one.** The model judges each
source separately (`company_data_verdict`, `website_verdict`), and the script combines them
with a fixed rule, so the priority cannot drift:

| Company data (provider) | Website | Verdict | `source_agreement` | Max confidence |
|---|---|---|---|---|
| fit / not_fit | same | that verdict | `both_agree` | 1.0 (the only path to 0.9+) |
| fit / not_fit | no evidence or unclear | provider's verdict | `company_data_only` | 0.8 |
| no evidence or unclear | fit / not_fit | the website's verdict | `website_only` | 0.8 |
| fit / not_fit | the opposite | **provider's verdict** | `conflict` → `_conflicts.csv` for review | 0.6 |
| neither decisive | — | unclear | `neither` | 0.6 |

A single-source `fit` stays a `fit`. Conflicts are recorded in `web_data_conflicts` too.

Script: `skills/company-icp-classifier/scripts/classify.py`

## When To Use

- A list came from provider / Apollo / Crunchbase / a scraper, and its industry tags are not
  trustworthy (they let poor fits through, so verify them).
- The campaign targets a business model ("SaaS", "ecommerce", "agency") or a hard niche
  ("bankruptcy law firms", "DTC skincare", "HR-tech SaaS") that a tag cannot express.
- You want a saved "what does this company do" summary for every account (copy
  personalization, meeting prep, CRM notes).
- A final fit check before upload. Website status is reported in
  `web_site_status` and the no-website-data file. See Step 3.

## How It Works

| Stage | What happens | Cached in |
|---|---|---|
| 1. scrape | Homepage + up to 3 discovered pages (about, services/practice areas, product, pricing, shop, customers, plus the target's `page_hints`). Local httpx by default, or `--fetcher worker`. JS-only or blocked homepages retry through Cloudflare Browser Run (on by default). | `database/website-profiles/pages.jsonl` |
| 2. profile | The LLM writes a neutral company profile from company data (primary) + website text (secondary): summary, business model, specialties with focus level, evidence quotes tagged `[company_data]`/`[site]`, conflicts, confidence. | `.../profiles.jsonl` |
| 3. fit | The LLM classifies the company against a **target** (fit/not_fit/unclear) and/or a **client rubric** (verbatim `icp-scoring-prompt*.md`, its own tiers). | `.../fits.jsonl` |
| 4. export | `<stem>_classified.csv` (every input row + new columns), `_fit.csv`, `_unclear.csv`, `_conflicts.csv`, `_no_website_data.csv`, `_summary.md`. Never removes rows. | next to the input |

### The evidence basis of every row (`evidence_basis` column)

| Basis | When | What happens |
|---|---|---|
| `company_data_and_website` | usable lead-list company data + usable site text | both sources judged, combined by the rule above |
| `company_data_only` | the site could not be read (DNS failure, 403/bot wall, JS-only page) but the row has usable company data (a description field, or 3+ company fields) | **classified on the provider data alone** — a normal, valid classification, confidence ≤ 0.8. Listed in `_no_website_data.csv`. |
| `website_only` | usable site text, no useful company fields (e.g. a bare domain list) | classified on the website alone, confidence ≤ 0.8 |
| `none` | no site text and no usable company data | no LLM call. Verdict `no_data` / tier `no_data`. Listed in `_no_website_data.csv`. |

A failed fetch is never evidence against a company. Only the content decides.
`web_fetch_problem` records why the site was unreadable.

**Keywords are evidence, not verdicts.** The script counts business-model and target
keywords ("add to cart", "free trial", "chapter 7") and passes them to the LLM as hints.
The LLM decides. A `fit` needs 2+ verbatim quotes from either source, tagged `[company_data]`
or `[site]`. A bare industry tag can prove an entity type, not a niche focus.

Everything is resumable. Failed LLM calls are never cached, so a re-run retries them. A changed prompt, target, rubric, model, or
company data invalidates only the affected cache entries.

## Step 0 — Pick the mode and name the data source

| The user wants | Use |
|---|---|
| "Are these really SaaS / ecommerce / agencies?" | `--target targets/saas.json` (or `ecommerce.json`) |
| A niche segment ("bankruptcy law firms") | A target config (Step 1) |
| "Score these against <client>'s ICP" | `--client <client-folder>` |
| Both a gate and a tier | `--target ... --client ...` in one run |
| Just the summaries | `--stages scrape,profile,export` |

- `--company-data-source` names where the CSV columns came from. The prompts quote it.
  The default is `"company data provider"`. Pass `"Apollo"`, `"Crunchbase"`, `"Store Leads"`, and so on
  when that is the truth.
- Company data = every non-person column on the row. Names, emails, phones, and job titles
  are excluded, because this classifies the COMPANY. Use `--company-cols a,b,c` to choose
  the columns yourself. When several rows share a domain, their fields are merged.
- For `--client`, the resolver auto-picks only general rubrics (`icp-scoring-prompt.md`,
  `-v2.md`, `-v2.2.md`). Descriptor variants such as `-v2.4-company-hiring-signal.md` are
  listed, never auto-picked — pass them with `--icp-prompt <path>`. Tell the user which
  file and version you resolved before running.

## Step 1 — Write the target (the thinking step — do not skip for niches)

Copy `targets/_template.json`. The hard part is not describing the match. It is naming
the **look-alikes** that must fail. Before writing, ask: *what kinds of companies will a
keyword search for this niche also catch?*

Worked example — bankruptcy law firms (`targets/bankruptcy-law-firm.json`):
- `must_be`: a law firm → rejects debt-settlement companies whose whole site is about
  bankruptcy, and legal directories that list bankruptcy lawyers.
- `target_specialty` + `focus_required: primary_or_major` → rejects general-practice and
  personal-injury firms that list bankruptcy as one of 12 practice areas.
- `fail_if` names big-law restructuring groups → Kirkland & Ellis has a real restructuring
  practice (`focus=major`) and is still correctly `not_fit`.

`focus_required`: `primary` (the main business) · `primary_or_major` (main, or one of 2–3
core areas with its own pages) · `any_substantial` (includes "one of several") ·
`any_mention`. Use `any_mention` with an empty `target_specialty` for broad
business-model targets like SaaS.

Show the drafted target to the user before the test run. `--target-text "..."` works for a
quick look, but a config with `fail_if` is far more accurate on niches.

## Step 2 — Test on 10 rows, then run the full list

```bash
S=skills/company-icp-classifier
python3 $S/scripts/classify.py --input leads.csv --target $S/targets/<target>.json --limit 10
# review <stem>_first10_classified.csv with the user: fit_verdict, evidence_basis,
# fit_focus_level, fit_near_miss, fit_reason, fit_evidence. Tune the target (fail_if /
# near_misses) until 2 test rounds have no corrections. Then:
python3 $S/scripts/classify.py --input leads.csv --target $S/targets/<target>.json
```

More examples:
```bash
python3 $S/scripts/classify.py --input accts.csv --client acme
python3 $S/scripts/classify.py --input accts.csv --client acme --target $S/targets/saas.json
python3 $S/scripts/classify.py --input apollo.csv --target t.json --company-data-source "Apollo"
python3 $S/scripts/classify.py --input domains.txt --stages scrape,profile,export   # summaries only
python3 $S/scripts/classify.py --input big.csv --target t.json --fetcher worker --scrape-concurrency 40
```

Input: a CSV with a `company_domain` / `domain` / `website` / `url` column (auto-detected,
or `--domain-col`). If there is none, the work-email domain is used (free-mail skipped).
A `.txt` file with one domain per line also works (no company data, so `website_only`).

Key flags: `--limit N` · `--max-pages 4` (1–8) · `--fetcher local|worker` ·
`--no-browser-fallback` · `--workers 40` (LLM) · `--scrape-concurrency 25` ·
`--model moonshotai.kimi-k2.5` · `--company-data-source` · `--company-cols` ·
`--refresh-scrape | --refresh-profile | --refresh-fit` · `--out-dir` · `--stages`.

## Step 3 — Review the no-website-data list and `unclear`, then hand off

- `<stem>_no_website_data.csv` lists every row classified without website text: the
  `company_data_only` rows (with their provider-based verdict and capped confidence) and the
  `none` rows (`no_data`). `web_fetch_problem` says why the site failed.
  - `web_site_status=dead_or_error` (DNS failure) means the
    domain does not resolve. Email to that domain will bounce. Drop those rows before
    upload, whatever the verdict.
  - `blocked` / `thin_content` sites are live, but we could not read them. A
    `company_data_only` fit there is a normal provider-based fit (confidence ≤ 0.8).
- `<stem>_conflicts.csv` lists rows where provider and the website disagree. The verdict
  follows provider, at confidence ≤ 0.6. Spot-check these: a stale or wrong provider record is
  the one case where this rule gets it wrong, and the file is the safety net.
- `unclear` means the evidence could not answer the question. It is never a guess.
  Review `<stem>_unclear.csv`. Do not upload these as fits.
- Downstream, keep `fit` rows. Then remove competitors and gateway domains → `/email-verify` → `/company-name-cleaner` → upload.

## Output Columns

| Column | Meaning |
|---|---|
| `evidence_basis` | company_data_and_website · company_data_only · website_only · none |
| `web_site_status`, `web_fetch_problem` | live · thin_content · parked_or_for_sale · dead_or_error · blocked · redirected_elsewhere, and why the site was unreadable |
| `web_summary` | "Company does X for Y. Main offerings. One key fact." (saved, reusable) |
| `web_business_model` / `_detail` | saas, ecommerce_brand, law_firm, legal_directory_or_lead_gen, agency, … + precise detail |
| `web_specialties` | `specialty [focus]` list — focus = primary / major / one_of_several / mentioned_only |
| `web_primary_offering`, `web_customer_type`, `web_target_customers`, `web_industries_served`, `web_sells_online` | profile facts |
| `web_evidence`, `web_data_conflicts`, `web_profile_confidence`, `web_pages_read` | quotes tagged `[company_data]`/`[site]`, provider-vs-website conflicts, 0–1, pages fetched |
| `fit_verdict`, `fit_score`, `fit_confidence` | fit (70–100) · unclear (40–69) · not_fit (0–39) · no_data |
| `fit_source_agreement`, `fit_company_data_verdict`, `fit_website_verdict` | both_agree · company_data_only · website_only · conflict · neither, plus each source's own verdict |
| `fit_focus_level`, `fit_entity_type`, `fit_near_miss` | why: focus found, what it really is, which trap it matched |
| `fit_reason`, `fit_evidence`, `fit_failed_criteria` | one sentence + quotes + unmet requirements |
| `icp_qualified`, `icp_tier`, `icp_score`, `icp_confidence`, `icp_reason`, `icp_disqualifier`, `icp_signals`, `icp_friction_flags`, `icp_raw` | client-rubric verdict (both rubric output shapes normalized; `icp_tier=no_data` when there is no evidence) |

With 2+ `--target` flags, fit columns get a prefix: `fit_<target>_verdict`, and so on.

## Cost and speed

- Profiles are saved, so a second target on the same list costs less than the first.
- The summary file shows the real tokens and cost of each run. Test a few rows and work out the full cost before you continue.
- Rows with no evidence make no model call.
- Test a new model on your known answers before you switch.

## Evals

Build a known-answer set before you trust a target. Include the look-alikes: a directory, a consultancy, a vendor that sells *to* the niche, a dead site and an empty row. Rerun it after every change to a prompt or target.

## Prompts

- `prompts/profile.md` — the company profile from company data (primary) + website text
  (secondary), including the single-source rules.
- `prompts/target_fit.md` — judges each source separately, then the ordered procedure:
  site → entity → focus → near-miss → match → evidence rule → verdict.
- Client rubrics are always used **verbatim** from `clients/<client>/context/`.
  The user message frames the provider data as primary and the website as corroboration.
  Never edit rubrics here.

When you edit a prompt, bump `PROFILE_PROMPT_VERSION` or `FIT_PROMPT_VERSION` in the script.

## Gotchas

- The store (`database/website-profiles/*.jsonl`) is append-only and gitignored. The latest
  entry per domain/key wins. Export only uses fits made against each domain's current profile.
- `--fetcher worker` needs `CLOUDFLARE_WORKER_URL` + `CLOUDFLARE_WORKER_KEY` in `.env`.
  Browser Run needs `CLOUDFLARE_API_TOKEN` (the Browser Rendering token) +
  `CLOUDFLARE_ACCOUNT_ID`.
- Some sites sit behind Cloudflare's own bot wall, and Browser Run can fail there too.
  Those rows fall back to `company_data_only`, or `unclear` when the data is thin.
- TLS stays verified. Only public page reads retry without verification after a
  certificate error, on a separate client that never carries a credential.
- This judges the COMPANY. For person lists, pair it with a persona/title gate — a great
  company does not make every contact a fit.
