# API Quirks and Known Limitations

Known bugs, rate limits, and workarounds by tool. Update when new issues are discovered.

---

## LinkedIn (via Apify / PhantomBuster)

**LinkedIn Jobs search cap:** Max 1,000 results (100 pages × 10 jobs) regardless of how many results the search claims to return. Workaround: "sliced bread method" — break searches into small batches by date range, geography, or company size to access the full result set.

**PhantomBuster session expiry:** LinkedIn session cookie expires every 2–3 weeks. When PhantomBuster starts returning empty results, the session needs refresh. Set a calendar reminder. Always keep a fresh session cookie on hand.

**LinkedIn automation detection:** Automated login to LinkedIn triggers security checks. Use a fingerprintless browser + residential IP proxy for manual login activities. Do not use automated login for LinkedIn — always log in manually first.

**LinkedIn profile emoji contamination:** Some LinkedIn users include emojis in their first/last name fields (e.g., "Bruce 🎸"). When extracting names for personalization, always run a formula to strip non-alphanumeric characters before inserting into email copy.

---

## Apify

**Rate throttling:** Apify throttles at high volume — typically after 1,000 records in a single run for some actors. Split large jobs into multiple smaller runs.

**Actor reliability:** Actor quality varies significantly. For any source, check the actor's GitHub issues and recent run history before using in production. Pick actors with 100K+ runs and recent updates.

**pintostudio~youtube-transcript-scraper input:** Requires `videoUrl` field (not `startUrls`). Returns data nested under `data[]` array: `[{data: [{start, dur, text}]}]` — extract from `item[0].data`, not top level.

**streamers~youtube-scraper:** Returns channel videos sorted by `order` field (0 = newest). `subtitles` field returns null — use pintostudio actor for transcript extraction instead.

**Webhook push to Clay:** Apify → Clay webhook pushes data in real time. Use for positive-response enrichment triggers. Configure in Apify actor settings under "Integrations."

---

## OpenAI / Clay AI Columns

**"AI" capitalized = spam word:** Using "AI" (capital A, capital I) in email copy triggers spam filters. Use "Ai" instead. Confirmed as causing zero positive replies until the fix was applied.

**Cached inputs:** Put ALL context (product description, examples, constraints) in the system prompt. Only the variable (company description, LinkedIn URL, etc.) goes in the user message. Many providers charge less for repeated input.

**Two-task AI failure:** Asking AI to research AND write copy in one prompt produces worse results than splitting into two sequential calls. Research first → write second.

**Model selection at scale:**
- **GPT-5 Nano:** Best cost/quality for high-volume standardized tasks (ICP classification, lead scoring, creative ideas bullets)
- **GPT-4o mini:** Fallback if 5 Nano unavailable; slightly less accurate at same price point
- **GPT-4o:** Reserve for one-time deep research, not bulk enrichment

**Clay 50K row table limits:** Clay tables max out at 50,000 rows. At 1M+ leads/month, this becomes a bottleneck. Workaround: multiple tables, or switch to custom Railway-based processing system.

**Clay workspace row limit:** 12.5M rows per workspace. Deleting tables when full can take days. Plan for this at scale.

---

## PlusVibe

**Sending ramp-up is DAILY-only, never weekly.** `rampup_daily_inc` (and `bulk_rampup_daily_inc`) increments the sending limit *every day* — there is no period/unit field to make it weekly. A 5→8/day ramp with `inc=1` therefore completes in 4 days, not 4 weeks. To enforce a weekly cadence you must leave `is_slow_rampup` off and step the hard `daily_limit` ceiling once a week yourself. See `scripts/plusvibe-inbox-rampup.py` for the working pattern (derives each inbox's target from its own `warmup_enb_dt`, so it's idempotent and a missed week self-corrects).

**`3d_bounce_rate` returns `-1`, not `0`, when there's no send history.** Every inbox at `daily_limit: 0` reports `-1`. Treat negative values as *unknown* and exclude them from any fleet average — averaging the sentinel in will drag the mean far below any real threshold and silently mask a genuine bounce spike on the few inboxes that are actually sending.

**Warm-up start date lives on `warmup_enb_dt`** (top level of each `/account/list` record, not inside `payload`). This is the field to gate sending-limit changes on — `timestamp_created` is when the inbox was added, which can predate warm-up activation by days.

**`/account/list` caps at 500 per page** and `/tags/list` rejects `limit > 100` with a validation error. Paginate with `skip`; dedupe by `id` since pages can overlap.

**Tag filtering works on `/account/list`** via `?tags=<tag_id>` (comma-separated for multiple). Far cheaper than pulling the whole fleet and filtering `payload.tags` client-side.

---

## Smartlead / Instantly

**Instantly per-stored-lead billing:** Instantly charges per lead stored in a campaign, not per email sent. After leads have been emailed, delete them from the campaign to stop accruing charges. Set up automation to delete leads post-send.

**Smartlead split test auto-optimization:** Smartlead can automatically route new leads to the winning variant based on positive reply rate. Always enable this — don't run static 50/50 splits indefinitely.

**Smartlead webhook → Clay:** Configure under Smartlead "Automations" → trigger on positive reply → POST to Clay webhook URL. Use for retroactive signal enrichment on positive responders.

**Reply detection timing:** Smartlead processes positive replies within minutes. For time-sensitive follow-up, set the webhook to fire as soon as a reply is marked interested.

---

## Lead Magic / Email Waterfall

**Catch-all domains:** Lead Magic returns "catch-all" for domains that accept all emails regardless of whether the mailbox exists. Always run catch-all results through Bounceban (SMTP handshake verification) before sending. Do not trust catch-all as valid.

**Wiza speed:** Wiza is slower than Lead Magic but more accurate for LinkedIn-sourced contacts. Use as secondary verification, not primary.

**Waterfall order:** Lead Magic first → Bounceban for catch-alls → Wiza for not-found → Lead Magic enrichment (find mode) → AI internet scraper. Run in this order to minimize cost.

---

## Exa.ai

**Twitter/X blocked:** Exa's bot is blocked by Twitter/X. Any Exa query targeting Twitter content returns empty results. Workaround: use Serper.dev (Google Search API) for any Twitter/X data.

**Company search:** Use `search()` with `category=company` for structured company profiles. Raw web search without category returns noisier results.

---

## Apollo

**Never use Apollo API credits for list building:** Apollo API credits are expensive. Always build lists in the Apollo UI, export as CSV, and process that way. API credits are only for real-time enrichment where Apollo is the only source.

**Apollo native API for enrichment (not list building):** When you need real-time data on a specific company or contact, Apollo API is fine. For bulk list building, always use the UI export.

---

## Premium Inboxes

Check the vendor docs for the current version.

**Do not `source .env` for the key.** The `Digital_bloom_AI_premium_inboxes_API_key` line starts with stray text. Extract it with `grep -o 'Digital_bloom_AI_premium_inboxes_API_key=[^ ]*' .env | cut -d= -f2`.

**Auth is `x-api-token`, not `Bearer`.** The spec also lists a `bearerAuth` scheme. No endpoint uses it.

**Prices are in cents.** Divide `items[].unitPrice` by 100.

**The billing cycle is 4 weeks, not 1 month.** 13 cycles per year. Monthly-equivalent = cycle price × 13 / 12.

**Read endpoints return plaintext inbox passwords.** `GET /client/subscription` (`data[].orders[].emails[].password`) and `GET /client/order` + `/client/order/{id}` (`emails[].password`). Strip `emails` before you save, print, or log a response.

**Domains are not a separate line item.** Subscription `quantity` = inbox count.

**`POST /client/purchase` takes about 30-45 seconds and spends money.** Use a timeout of 120 seconds or more. A concurrent purchase on the same workspace returns `400`. On a timeout, check `GET /client/order` before any retry, or you can buy the inboxes two times.

**`clientPurchaseBody.domains` is a string, not an array.** The separator is not in the spec. Confirm before the first API purchase.

**No PlusVibe value in the sequencer enum.** Use `Other - Indicated @ "Additional Information" Field Below` and name PlusVibe in `additionalInfo`. EmailBison is `Bison`.

**Rate limit: 100 requests per minute per token.** A `429` includes `Retry-After`.

---

## Hypertide

**Layover grace period:** When you cancel a domain in Hypertide, it remains active for 18 days before deletion. Use this window to migrate sending to new domains without any gap in volume.

**Relay reply forwarding:** After the 18-day grace period when the inbox is deleted, Hypertide Relay forwards any incoming replies to your new inbox. Configure this before cancelling domains to avoid losing positive replies during infrastructure rotation.

