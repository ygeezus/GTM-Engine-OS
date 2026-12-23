---
name: mailtester-ninja-verify
description: Bulk email verification via the MailTester Ninja API. Deliverable-only output, rate-limited to the account tier, resumable. Use when verifying an email list before an ESP upload or campaign launch, cleaning a stale list, or when mails.so / MillionVerifier credits are depleted. Trigger phrases - verify emails, MailTester, mailtester ninja, check deliverability, clean this list, email verification at scale.
---

# Email Verification via MailTester Ninja

Bulk email verifier using the MailTester Ninja REST API. Verifies deliverability
and writes a deliverable-only list plus a `_removed` split, following the workspace
List Hygiene and deliverable-only rules.

## When to Use

- After enrichment (Blitz, Apollo, Prospeo, LeadMagic) and before any ESP upload
- Cleaning existing campaign lists to drop undeliverable addresses
- Before any cold email launch to protect sender reputation
- When bounce rates spike and a list needs re-verification
- As a fallback when mails.so or MillionVerifier credits are depleted

Use one verifier per list, so results stay comparable.

## Prerequisites

- MailTester Ninja subscription key in `.env` as `MAILTESTER_NINJA_API_KEY`.
  Never hardcode it in a skill, script, or doc. Always read it from `.env`.
- The stored value is wrapped in braces, e.g. `{sub_xxx}`. Strip the `{` and `}`
  before use. The script does this automatically.
- A CSV with an `email` column (other columns are preserved on output).

## API Reference

**Endpoint:** `GET https://happy.mailtester.ninja/ninja`
**Auth:** query param `key=<subscription key, braces stripped>`

### Request

```
https://happy.mailtester.ninja/ninja?email=john.doe@company.com&key=YOUR_KEY
```

| Param | Required | Description |
|-------|----------|-------------|
| `email` | yes | address to verify |
| `key` | yes | subscription key, braces stripped |

### Response

```json
{
  "code": "ok",              // ok | ko | mb
  "message": "Accepted",     // Accepted | Rejected | Catch-All | No MX | Mx Error | Timeout | Limited | SPAM Block
  "domain": "company.com",
  "mx": "aspmx.l.google.com",
  "user": "John.doe",
  "connections": 1,          // live simultaneous connections on the key
  "limit": 100000,           // daily cap for this key
  "rate": 1                  // rolling request counter in the current window
}
```

### Code -> verdict -> action

| code | message examples | verdict | action |
|------|------------------|---------|--------|
| `ok` | Accepted | deliverable | **keep** |
| `ko` | Rejected, No MX, Mx Error | undeliverable | remove |
| `mb` | Catch-All, Timeout, Limited, SPAM Block | risky / unknown | remove |

Deliverable-only is mandatory: only `code == ok` reaches the deliverable file.
`ko` and `mb` go to the `_removed` file with the message as the reason. Never mix
risky/catch-all into the send list (workspace deliverable-only rule).

### Rate limits (per account tier)

| Tier | Burst | Daily cap | Sustained |
|------|-------|-----------|-----------|
| Pro | 11 emails / 10 s | 100,000 | ~1.1/s |
| Ultimate | 23 emails / 10 s | 200,000 | ~2.3/s |

The `limit` field in the response is the daily cap (100k = Pro, 200k = Ultimate).
Caps scale with the quantity multiplier bought at purchase. The script enforces a
sliding-window limiter and will not exceed the burst. Bounded concurrency (default
4 threads) is safe because the global limiter caps throughput regardless.

## Limitation - Google / consumer MX return Catch-All

Gmail, Yahoo, and Google-Workspace-hosted domains block SMTP-level verification, so
they come back `mb` / `Catch-All` and get removed by deliverable-only. This is the
same collapse seen with mails.so and MillionVerifier on Google MX. For lists heavy
on consumer or Google-hosted domains, expect a large `_removed` catch-all bucket;
those are not confirmed-bad, only unverifiable. Decide per campaign whether to keep
catch-all against a bounce budget (default: remove).

## Run It

```bash
# 10-row test first (workspace rule: test before scaling)
python3 scripts/mailtester_verify.py --input leads.csv --out-prefix out/leads

# full run, Ultimate tier, resumable
python3 scripts/mailtester_verify.py \
  --input leads.csv --out-prefix out/leads --tier ultimate --resume
```

Flags: `--email-col` (auto-detected if omitted), `--tier pro|ultimate`,
`--concurrency N` (default 4), `--resume` (skip emails already in the checkpoint),
`--env` (path to `.env`).

## Outputs

| File | Contents |
|------|----------|
| `{prefix}_deliverable.csv` | `code == ok` only, all original columns preserved -- safe to send |
| `{prefix}_removed.csv` | everything else, with `mt_removal_reason` |
| `{prefix}_verified.csv` | every row with verdict columns (`mt_code`, `mt_message`, `mt_status`, `mt_mx`) |
| `{prefix}_checkpoint.jsonl` | resume checkpoint, one verified email per line |

## Checkpoint / resume

Every verified email is appended to the checkpoint immediately. Re-run with
`--resume` to skip verified emails and continue after an interruption or a daily-cap
stop. Safe to kill and restart.

## Security

- Key lives only in `.env` (gitignored). Never commit it.
- The script silences httpx request logging so the key (in the query string) never
  reaches logs or the terminal.

## Next step after verification

Deliverable file -> company-name-cleaner -> ESP upload. Re-verify lists older than
90 days (addresses go out of date).
