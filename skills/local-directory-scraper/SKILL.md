---
name: local-directory-scraper
description: "Builds lead lists from public directories, association websites, local business listings, and Google Maps. Picks the scraper by source (Instant Data Scraper, Python requests + BeautifulSoup, Apify GMB zip code by zip code), checks robots.txt, cleans and dedups data, enriches missing emails with Blitz API, writes local personalized first lines, and outputs a campaign-ready CSV. Trigger phrases: \"scrape [directory/association]\", \"build list from [website]\", \"local business leads\""
---

# Local Directory Scraper

> **Data rule:** archive every raw provider response and keep every field.

## When to use
- User says "scrape [directory/association]", "build list from [website]", "local business leads"
- User needs leads from a public directory, association website, or local business listing
- User wants to target a specific geography or niche via directory data

## Process
1. Identify target directory/source and assess structure:
   - Simple HTML table → Instant Data Scraper (Chrome extension)
   - Paginated listing → Custom Python scraper (requests + BeautifulSoup)
   - Google Maps → Apify GMB scraper (zip code by zip code)
   - Association directory → Custom scraper tailored to their site structure
2. Check robots.txt before scraping
3. Build or configure scraper:
   - Extract: company name, address, phone, website, contact person, email (if visible)
   - Handle pagination and rate limiting
   - Save raw data to CSV
4. Validate and clean data:
   - Verify emails if found directly
   - For companies without emails: run through Blitz API enrichment
   - Deduplicate against existing Supabase records
5. AI personalization layer:
   - Reference local landmarks, events, or news
   - Mention specific directory/association membership
   - Create personalized first lines that show local knowledge
6. Output campaign-ready CSV

## Tools Required
- **Instant Data Scraper** -- Chrome extension for simple table-based directories
- **Python (requests + BeautifulSoup)** -- Custom scrapers for complex sites
- **Apify GMB scraper** -- Google Maps data (most reliable method)
- **Blitz API** -- Email enrichment for companies without visible contact info
- **PhantomBuster** -- LinkedIn profile scraping (cookie expires every 2-3 weeks)

## Rules
- Always check robots.txt before scraping. Respect rate limits.
- For Google Maps: scrape zip code by zip code. Don't try to pull entire metro areas in one query.
- Instant Data Scraper works best for simple HTML tables. For anything dynamic/JS-rendered, use Python or Apify.
- Apify rate limits at ~1,000 records then throttles. Build pagination delays.
- Personalization should reference LOCAL details (landmarks, events, community orgs) -- not generic.
- Never claim scraped emails are valid without verification.
- For LinkedIn scraping: PhantomBuster is stable but cookie expires every 2-3 weeks. Build refresh into workflow.
- Reference `knowledge/tool-routing-matrix.md` for tool routing by source type.

## Output Format
- CSV with columns: company_name, address, city, state, zip, phone, website, contact_name, contact_email, email_verified, directory_source, personalized_line
- Terminal summary: source directory, total scraped, enriched count, verified emails, estimated campaign size
