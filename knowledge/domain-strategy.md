# Domain Strategy — Rotation, Naming, and Lifecycle

---

## Domain-to-Mailbox Ratios

- **3 mailboxes per domain** (standard) — e.g., first@domain.com, second@domain.com, info@domain.com
- **20 emails/day per mailbox** — never exceed this
- **Maximum sends per domain per day:** 3 mailboxes × 20 = 60 emails/day per domain
- **For 1,000 emails/day:** need ~17 active domains minimum

---

## Domain Naming Conventions

Never use your primary brand domain for cold outreach. Use variations:

Good patterns:
- `get[brand].com`, `try[brand].com`, `[brand]hq.com`
- `[brand]app.com`, `use[brand].com`, `[brand]io.com`
- Generic non-branded: `outreachmail.com`, `salesteam.co`

Avoid:
- Your primary domain (protect brand reputation)
- Domains that sound spammy (`bestdeals`, `freeoffer`, etc.)
- Misspellings of known brands

---

## Rotation Systems

### The 3-Set System (for high volume)

**Odd Set:** Active sending domains — used during the first half of the month (odd-numbered days)
**Even Set:** Active sending domains — used during the second half of the month (even-numbered days)
**Burner Set:** Always in warmup only — never used for real sends; pure reputation maintenance

How it works:
- Each set runs for ~2 weeks at a time
- While one set is sending, the other is resting and warming
- Burner set is always ready to swap in if odd/even set develops problems
- Monthly rotation keeps domain reputation fresh

**Diagnosing problems with this system:**
If results drop, swap to the burner set. If performance recovers → infrastructure problem. If it doesn't → copy or offer problem.

### The A/B Rotation System (simpler)

**Group A:** Active in Month 1, resting in Month 2, active again in Month 3
**Group B:** Resting in Month 1, active in Month 2, resting in Month 3

Tag inboxes in Hypertide: half as "Group A," half as "Group B"
Campaign naming convention: `[client] [industry] [launch date] [Group A or B]`

**Why this is valuable:** When Group B underperforms vs. a proven offer on Group A, you know it's an infrastructure problem, not an offer problem. The naming makes this diagnostic obvious.

### Disposable Domain Approach (for maximum freshness)

Buy domains, use for 1–2 months, discard. Don't try to recover aged domains.

Best for: agencies at very high volume who'd rather buy cheap domains than manage rotation complexity.
Requires: stockpile of pre-warmed domains always ready to deploy.

---

## Domain Lifecycle

### Retirement Triggers (kill and replace when any of these occur)
- Domain stays well below your other domains
- Hard bounces rise suddenly
- Complaints appear
- Google Postmaster shows "Bad" domain reputation
- Domain age exceeds the rotation window (for disposable approach)

### Seamless Replacement with Hypertide
1. Identify underperforming domain
2. Cancel in Hypertide → **Layover kicks in** (18-day grace period — domain stays live for sends)
3. Set up and warm new domain immediately (day 1 of grace period)
4. After 18 days, old domain is deleted → **Relay kicks in** (replies to old domain forwarded to new)
5. Zero gap in sending volume, zero lost replies

---

## TLD Longevity

| TLD | Longevity | Notes |
|---|---|---|
| `.com` | Best | Buy during Porkbun/Namecheap sales for bulk discount |
| `.org` | Good | Slightly more trusted than .info |
| `.co` | Good | Minor flag in some filters |
| `.info` | Burns faster | Often a shorter useful life |
| `.biz` | Burns faster | Similar to .info |
| `.xyz`, `.top` | Avoid | Immediate spam signal in most filters |

**Pro tip:** Set domain price alerts on Porkbun and Namecheap. Buy `.com` domains in bulk (50–100) during sale periods. Keep a stockpile for emergency swaps.

---

## Work out how many you need

Start from how many people you can answer well each day. Divide by a low, safe volume per inbox, then by a few inboxes per domain.

Always maintain a warmup/burner set equal to your active sending set size.
