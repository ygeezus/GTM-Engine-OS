---
name: seo-content-writer
description: "Researches a target keyword (Keywords Everywhere, Data for SEO), scrapes and analyzes the top 10 results for content gaps, and writes an article better than page 1 using founder transcripts and expertise. Formats for CMS publishing and can schedule up to 3 articles per day via Railway cron. Never publishes without review unless set up as an automated pipeline. Use to build organic search traffic. Trigger phrases: \"write SEO article\", \"create content for [keyword]\", \"publish blog post\", \"SEO content pipeline\""
---

# SEO Content Writer

## When to use
- User says "write SEO article", "create content for [keyword]", "publish blog post"
- User wants to build organic traffic through search-optimized content
- User wants to set up automated content publishing pipeline

## Process
1. Research target keyword:
   - Keywords Everywhere API for volume, difficulty, related terms
   - Data for SEO API for SERP analysis
2. Scrape top 10 results on page 1 for the target keyword
3. Analyze content gaps: what are they all saying vs. what's missing?
4. Combine with founder transcript/expertise as unique differentiator
5. Write article that's BETTER than page 1, not just different:
   - Include unique insights from transcripts
   - Add data/examples competitors don't have
   - Structure for featured snippets where applicable
6. Format for CMS publishing (API or manual)
7. For automated pipeline: schedule via Railway cron for up to 3/day

## Tools Required
- **Keywords Everywhere API** -- Keyword research and volume data
- **Data for SEO API** -- SERP scraping and analysis
- **Exa** -- Alternative for researching competitor content
- **Railway** -- Cron hosting for automated publishing schedule
- **CMS API** -- WordPress, Webflow, or Ghost for publishing

## Rules
- Content must be BETTER than page 1 results, not just different. Don't publish mediocre content at scale.
- Use real expertise (transcripts, case studies) as the differentiator. AI-only content without unique insight won't rank.
- Never publish without review unless explicitly set up as automated pipeline.
- Exa can't scrape Twitter -- use Serper.dev for any social media research.
- For transcript sources: use `scrape_multi_channel_transcripts.py` for 2+ channels, `scrape_youtube_transcripts.py` for single channel.
- Check `transcripts/` folder for already-scraped transcript files before re-scraping.

## Output Format
```
# [Article Title] — SEO Content

## Target Keyword: [keyword]
## Search Volume: [monthly]
## Difficulty: [score]

---

[Full article in markdown]

---

## SEO Notes
- Primary keyword: [X] (used X times)
- Secondary keywords: [list]
- Word count: [X]
- Competing articles analyzed: [X]
- Unique angle: [what makes this better than page 1]
```
