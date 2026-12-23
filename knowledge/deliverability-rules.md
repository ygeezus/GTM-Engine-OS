# Deliverability Rules — 2026

Technical requirements for cold email deliverability. Apply to every new infrastructure setup and every campaign launch.

---

## Non-Negotiable Rules

**Only Google or Microsoft inboxes. No SMTPs.**
Every major spam filter update burns SMTP providers harder than Gmail/Outlook. SMTPs that seem to work will fail within 3 months. Validated at scale across 4M+ emails/month of operations.

**Sending limits: 20 emails/day per mailbox maximum.**
Going over this is the fastest way to trigger spam flags on a new domain.

**No links in any email until you get a reply. Ever.**
Links are the single biggest deliverability risk in cold outreach. No links in Email 1, Email 2, Email 3, or any follow-up — not until the prospect replies. Reference your URL as plain text: `imagine (dot) art` not a hyperlink. Only send links after a reply is received.

---

## Domain Setup (Technical)

### Required DNS Records (all three, no exceptions)
- **SPF:** `v=spf1 include:_spf.google.com ~all` (for Gmail-hosted domains)
- **DKIM:** 2048-bit key minimum. Enable in Google Workspace or Microsoft 365 admin panel.
- **DMARC:** `v=DMARC1; p=quarantine; rua=mailto:dmarc@yourdomain.com` — start with quarantine, move to reject after 30 days of clean sending
- **Reverse DNS:** PTR record must match the sending domain

### TLD Selection
1. `.com` — preferred, buy during Porkbun/Namecheap sales
2. `.org`, `.info`, `.co`, `.biz` — acceptable, but may lose reputation sooner
3. Avoid: `.xyz`, `.top`, `.click` — flagged by spam filters immediately

---

## Warmup Requirements

**Minimum:** 2 weeks before any campaign sends
**Ideal:** 6 weeks — domains warmed for 6 weeks last significantly longer and perform better

**Warmup findings:**
- Warmup does NOT improve initial deliverability — it maintains long-term domain health
- Skipping warmup = domain burns faster, not that it won't work at first
- Use Instantly Warmup or Smartlead's built-in warmup; keep warmup network inboxes separate from your active sending network

---

## Spam Trigger Checklist

Before any campaign goes live, verify:

| Trigger | Rule |
|---|---|
| "AI" (capital A, capital I) | Confirmed spam word — use "Ai" instead |
| Links in Email 1 | Block entirely until reply received |
| Images | Never include in cold outreach |
| Link shorteners (bit.ly, etc.) | Immediate spam flag |
| "Unsubscribe" language | Triggers commercial email filters |
| HTML formatting | Plain text only for cold outreach |
| Spintax over 15 variables | Hurts deliverability; optimal 3–5 variants |
| Subject line all-caps | Spam indicator |
| Multiple exclamation marks | Spam indicator |

---

## Deliverability Health Monitoring

### Metrics to Watch (check weekly)
- **Human replies:** a sudden drop usually means delivery, not copy
- **Hard bounces:** should be close to none. A rise points to the list
- **Spam complaints:** treat every one as a warning

### Domain Kill Threshold
Rest or replace a domain that stays well below the others after you find out why.
Use Hypertide Layover (18-day grace period after cancellation) to bridge without gaps in send volume.

### Testing Tools
- **EmailGuard:** ESP hostname detection + spam filter score check
- **Mail Meteor:** Spam filter testing — run before any new copy goes live at scale
- **Google Postmaster Tools:** Monitor domain reputation for Gmail sending

---

## ESP Routing by Target Inbox Type

Match your sending infrastructure to the target's inbox provider:

| Target's Email Provider | Send From | Sequencer |
|---|---|---|
| Gmail (personal/Google Workspace) | Gmail inboxes | Instantly or SAS Mail |
| Outlook / Microsoft 365 | Outlook inboxes | Smartlead |
| Enterprise (ProofPoint, Mcast, Barracuda) | Gmail inboxes via SAS Mail | SAS Mail |
| Custom SMTP | Gmail inboxes | Smartlead |

**Why this matters:** Gmail → Gmail gets significantly better inbox placement than Outlook → Gmail.

**Enterprise ESP warning:** ProofPoint, Mcast, and Barracuda block standard cold email at high rates. Either use SAS Mail with Gmail inboxes or exclude enterprise ESPs from cold campaigns entirely.

Detect inbox type per lead using EmailGuard's hostname lookup API in Clay before campaign loading.
