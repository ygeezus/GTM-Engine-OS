---
name: google-search-operators
description: "Google search operator library and Serper runner for account research and signal detection. One recipe = one question per row (careers page, ATS + open roles, Workday roles, keyword on their site, LinkedIn people, LinkedIn jobs, hiring posts, Instagram creator partnerships, funding news by date, files on site). Every recipe is tested against known-answer companies, filters results in code, and archives raw responses. Triggers on \"google search operators\", \"site: search\", \"google dork\", \"search operator\", \"serper\", \"serp api\", \"x-ray search\", \"find their careers page\", \"which ATS\", \"are they hiring\", \"creator partnerships\", \"influencer partnerships on instagram\", \"find people on linkedin via google\"."
---

# Google Search Operators + Serper Runner

**Use when:** you need one fact per account that no structured API sells, and Google has indexed it: a careers page, an ATS board, a keyword on their own site, creator posts that tag the brand, a dated news hit.

**Do not use when:** a structured source has the field. Search fills gaps and finds signals. It is not a database.

Google changes how it treats these, so try a few known companies before a large run.

## 1. Run it

```bash
cd skills/google-search-operators
python3 scripts/serp_search.py --balance                 # credit per Serper key
python3 scripts/serp_search.py --list                    # recipes
python3 scripts/serp_search.py --q 'site:jobs.lever.co/palantir'    # one ad-hoc query

# Always test 10 rows first, then the full list
python3 scripts/serp_search.py --recipe ats_roles   --csv in.csv --out out.csv --limit 10
python3 scripts/serp_search.py --recipe site_keyword --csv in.csv --var keyword="IPC-2221" --out out.csv --max-queries 600
python3 scripts/serp_search.py --recipe linkedin_people --csv in.csv --var titles="VP Sales|Head of Sales" --out out.csv
python3 scripts/serp_search.py --recipe funding_news --csv sites.csv --var after=2026-10-01 --out out.csv
```

Input CSV columns (lowercase): `domain`, `company`, `handle` (Instagram), `title`, `titles` (pipe-separated), `keyword`, `slug` (ATS board slug, default = domain root), `news_site`, `after`, `filetype`, `role`. `--var key=value` sets a campaign constant for every row.

Output columns per recipe `<r>`: `<r>_hit`, `<r>_count`, `<r>_top_url`, `<r>_urls` (up to 5), `<r>_evidence` (title + snippet), `<r>_status` (`ok` / `empty` / `ERROR: ...` / `skipped: missing x`), `<r>_query`, `<r>_needs_judge`. Raw responses go to `<out>.raw.jsonl`. A re-run resumes from that file.

**Built-in guards (code, not prose):** `--max-queries` cap (default 50), key failover across `SERPER_API_KEY` … `_5` by balance, concurrency 5 (the account `rateLimit`), one retry on an empty result, and 3 tries on 429/5xx. Any failure that remains becomes an `ERROR` row, never an abstain.

## 2. Recipes

Full templates and filters: `recipes.json`.

| Recipe | Query template | Judge? |
|---|---|---|
| `careers_page` | `site:{domain} ("careers" OR "hiring")`, fallback `site:{domain}/careers` | no |
| `ats_roles` | `site:jobs.ashbyhq.com/{slug} OR site:job-boards.greenhouse.io/{slug} OR site:boards.greenhouse.io/{slug} OR site:jobs.lever.co/{slug} OR site:apply.workable.com/{slug}` | no |
| `ats_by_name` | `(site:jobs.ashbyhq.com OR …) "{company}"` + slug filter | no |
| `workday_roles` | `site:myworkdayjobs.com "{company}" "{title}"` | no |
| `site_keyword` | `site:{domain} "{keyword}"` + literal-phrase filter | **yes** |
| `linkedin_people` | `site:linkedin.com/in "at {company}" ("T1" OR "T2")` | **yes** |
| `linkedin_jobs` | `site:linkedin.com/jobs/view "{company}" "{title}"` + `-at-{slug}-` URL filter | no |
| `linkedin_hiring_posts` | `site:linkedin.com/posts "{company}" ("we're hiring" OR "is hiring") "{role}"` | **yes** |
| `creator_partnerships` | `site:instagram.com/p/ -inurl:{handle} "@{handle}" ("paid partnership" OR "#ad" OR "use code" OR "#sponsored")` + own-profile path filter | **yes** |
| `funding_news` | `site:{news_site} "raises" after:{after}` | yes, for company match |
| `file_on_site` | `site:{domain} filetype:{filetype}` | no |

**"Judge? = yes"** means a hit is a filter answer only. Before a hit drives copy, an LLM judge must clear it. Write one judge prompt, test it on known answers, and reuse it unchanged.

## 3. Operator reference: what Google honors (measured on Serper)

| Operator | Status | Evidence / note |
|---|---|---|
| `site:domain` | Works. Includes subdomains | Google docs: "not always exhaustive" and "not guaranteed". Staging hosts (`preprod.`) leak in, so filter them |
| `site:domain/path` (URL prefix) | Works. **Better than `inurl:`** | `site:linear.app/careers` 10/10, `site:jobs.ashbyhq.com/ramp` 10/10 |
| `"exact phrase"` | Mostly works | Google can fuzzy-match on `site:` queries. Always add a literal filter in code |
| `OR`, `( )` | Works | One question per query. Long OR chains return weaker matches |
| `-term`, `-site:` | Works | — |
| `-inurl:x` and `inurl:-x` | **Unreliable** | Both returned `instagram.com/gymshark/` (the excluded profile) at positions 1-2. Exclude in code |
| `inurl:x` | **Weak** | `site:linear.app inurl:careers` = 0/1, `site:ramp.com inurl:careers` = 2/10. Use a URL prefix or a keyword |
| `intitle:` | Works | `intitle:"head of revops" site:linkedin.com/jobs` 10/10 |
| `after:YYYY-MM-DD`, `before:` | Works | 10/10 and 6/6 inside the window. `tbs=qdr:h/d/w/m/y` does the same as a parameter |
| `filetype:` | Works, sparse | 1/2 real PDF |
| `AROUND(n)` | No measured gain | The same query without AROUND was equally on target. Do not rely on it |
| `+` | **No effect** | `site:x + "Careers"` returned the same 10 URLs as without the `+`. Google removed it in 2011 |
| `cache:`, `link:`, `info:`, `related:` | Reported removed or unreliable | cache: removed 2024, link: 2017 (secondary sources, not tested here) |

### Common advice that failed the test

1. `Site:{domain} + "Careers" OR "Hiring"`: the `+` does nothing. Write `site:{domain} ("careers" OR "hiring")`. A careers page proves a page, not hiring now. Count job-detail URLs for hiring now.
2. `Site:{domain} inurl:careers` scored 0/1 and 2/10. Use `site:{domain}/careers` or the keyword form.
3. `inurl:posts inurl:-{handle}` is wrong twice. Instagram post URLs are `/p/` and `/reel/`, not `/posts`. And `inurl:-x` does not exclude. Use `site:instagram.com/p/` and filter the handle's own paths in code. Bare `"ad"`, `"ambassador"` and `"code"` caused false hits (Palantir "Ambassador Brzezinski").
4. `site:boards.greenhouse.io` misses most Greenhouse boards. Greenhouse now serves `job-boards.greenhouse.io`. Search both.
5. `site:linkedin.com/in "{company}"` fails on generic names ("Linear" 5/10). Use `"at {company}"` or add the domain. A people database is better when you have one.

## 4. Edge cases

| Symptom | Cause | Fix |
|---|---|---|
| Identical query returns 7, then 0 | Google results change between calls | Runner retries an empty result once. One empty result never proves absence |
| Hit on a company that only mentions the target | Quoted name matches other boards/pages | URL slug filter (`/{slug}`) or `host_is_domain` |
| Ashby URL `jobs.ashbyhq.com/Linear` | Slugs keep their case | Filter is case-insensitive. Set `slug` per row when the root differs from the board slug |
| Staging or feature-flag pages (`preprod.`, `ecom.web.plp.shopify.fallback`) | Google indexes non-prod hosts | `drop_hosts` in the recipe. |
| A key shows a negative balance | Serper lets keys run below 0 | Runner reads `/account` and uses only keys with balance > 0, highest first |
| `skipped: missing handle` | Template variable not in CSV or `--var` | Add the column. |
