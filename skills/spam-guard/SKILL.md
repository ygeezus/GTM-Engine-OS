---
name: spam-guard
description: Always-on spam word filter and deliverability guardrails for all cold email copy. Scans subject lines, body, follow-ups, and CTAs against banned words, phrases, and formatting rules. Auto-triggers during any email copy generation.
---

# Spam Guard

Always-on spam and deliverability guardrails for every generated cold email output.

> Order: draft, plain-language edit, **spam guard**, preview, human approval, send.
>
> These lists are a house style that lowers risk. No word list can promise inbox placement. Volume, reputation and list quality matter more.

## When to Use This Skill

This skill is a **root dependency** -- it MUST run on every piece of cold email copy before it is approved, sent, or loaded into any ESP (any sending platform).

Auto-trigger when:
- Writing subject lines, openers, second lines, follow-ups, or CTA copy
- Running `/cold-email-sequence`, `/signal-campaign-builder`, or any skill that outputs email copy
- A deliverability checker or QA review flags a word or phrase
- Reviewing or editing existing campaign copy

## Rules

### Banned Single Words

Never use these words anywhere in email copy:

`get`, `bank`, `credit`, `access`, `open`, `compare`, `problem`, `now`, `billing`, `deal`, `finance`, `financial`, `claims`, `insurance`, `mortgage`, `soon`, `new`, `performance`, `freedom`, `home`, `sales`, `medical`, `urgent`, `life`, `marketing`, `investment`, `diagnostics`, `friend`, `cash`, `invoice`, `extra`, `purchase`, `free`

**On `free`:** use `complimentary`, not `no cost`, which is also on the list below.

### Banned Short Phrases

Never use these phrases:

`off chance`, `one time`, `all good`, `following up here`, `last note from me here`, `great fit`, `bumping this once`, `just following up once`, `circle back`, `one more quick follow-up`, `keep this open`, `compare notes`, `compare notes live`, `appreciate the reply`

### Banned Promotional / Pressure Wording

`$$$`, `50% off`, `100% guaranteed`, `100% free`, `100% off`, `100% satisfied`, `access now`, `act fast`, `act immediately`, `act now`, `action required`, `affordable deal`, `amazing`, `amazing deal`, `amazing offer`, `apply here`, `apply now`, `avoid bankruptcy`, `bargain`, `best bargain`, `best deal`, `best offer`, `best price`, `best rates`, `big profit`, `bonus`, `buy now`, `buy today`, `call now`, `can't live without`, `cash bonus`, `cash out`, `claim now`, `claim your discount`, `click`, `click below`, `click here`, `click this link`, `contact us immediately`, `deal ending soon`, `discount`, `don't delete`, `double your money`, `double your wealth`, `drastically reduced`, `earn`, `earn cash`, `earn extra income`, `earn money`, `easy income`, `exclusive deal`, `expires today`, `extra cash`, `extra income`, `fantastic`, `fantastic offer`, `fast cash`, `final call`, `for free`, `free access`, `free consultation`, `free gift`, `free membership`, `free money`, `free quote`, `free trial`, `full refund`, `get it now`, `get out of debt`, `get started now`, `giveaway`, `great news`, `guaranteed deposit`, `guaranteed results`, `hurry up`, `important information`, `immediately`, `increase revenue`, `increase sales`, `incredible deal`, `instant earnings`, `instant income`, `instant savings`, `investment advice`, `join millions`, `limited time`, `lowest price`, `make money`, `million dollars`, `money-back guarantee`, `must read`, `no catch`, `no cost`, `no obligation`, `no strings attached`, `once in a lifetime`, `only $`, `only available here`, `order now`, `order today`, `please read`, `price protection`, `profits`, `promise`, `pure profit`, `quote`, `risk-free`, `satisfaction guaranteed`, `save $`, `save big money`, `save up to`, `sign up free`, `special invitation`, `special offer`, `special promotion`, `supplies are limited`, `take action now`, `the best`, `this won't last`, `thousands`, `time limited`, `today`, `top urgent`, `trial`, `unbeatable offer`, `unbelievable`, `unlimited`, `urgent`, `what are you waiting for?`, `while supplies last`, `why pay more?`, `will not believe`, `winner announced`, `wonderful`, `you are a winner`, `you will not believe your eyes`

### Banned Phishing / Security-Warning Language

`access your account`, `account update`, `activate now`, `change password`, `click to verify`, `confirm your details`, `confidential information`, `data breach`, `download now`, `final notice`, `important update`, `immediate action required`, `install now`, `last warning`, `log in now`, `new login detected`, `password reset`, `payment details needed`, `phishing alert`, `security breach`, `security update`, `update account`, `verify identity`, `warning message`

### Banned Irrelevant Categories

These should never appear in any B2B cold email copy:

`100% natural`, `adult content`, `bet now`, `blackjack`, `casino bonus`, `cure for`, `diet pill`, `doctor recommended`, `fat burner`, `fast weight loss`, `free chips`, `free spins`, `gamble online`, `guaranteed weight loss`, `jackpot`, `lottery winner`, `medical breakthrough`, `miracle cure`, `natural remedy`, `no prescription needed`, `online betting`, `online casino`, `online pharmacy`, `pain relief`, `poker tournament`, `prescription drugs`, `reverse aging`, `risk-free bet`, `safe and effective`, `scientifically proven`, `secret formula`, `slots jackpot`, `spin to win`, `vip offer`, `weight loss`, `winning numbers`, `xxx`

## Rewrite Logic

### How to Fix Violations

- Rewrite hype into plain, observational language
- Replace pressure with permission
- Replace promotional wording with specific business language
- If a line sounds like an ad, coupon, scam, phishing message, or fake urgency -- rewrite it
- If a bump sounds filler-heavy or vague -- replace with a direct next-step question or clear closeout line
- If a value line uses fuzzy wording like `tight`, `fit`, `access`, or `problem` -- rewrite so operational meaning is explicit
- If a reply acknowledgement sounds low-status or unnecessary -- remove it and go straight to the next useful question
- If a sentence sounds polished in an AI way -- simplify until it reads like a person speaking plainly

### Token Variant Rules

Punctuation, hyphenation, splitting, or joining does NOT make a banned token safe if the root token is still obvious.

Examples:
- `cash-cycle` is still `cash` -- banned
- `invoice-line` is still `invoice` -- banned
- `extra-room` is still `extra` -- banned
- `purchase-cycle` is still `purchase` -- banned

### Names Are Never Changed

Spam Guard checks our own wording and the copy format. It never touches names.

- Never rewrite, shorten, abbreviate or drop a company name, brand name or person name because it contains a banned word. `Secret Sales`, `Actualize Marketing`, `SILAC Insurance` and `New Home Star` stay exactly as given.
- Never change the casing of a name for spam reasons (`ELEMIS` stays `ELEMIS`).
- The same applies to `{COMPANY}`, `{FIRST_NAME}` and any other name variable, and to subject lines that contain a name.
- Name cleaning for readability (removing `Inc`, `LLC`, a domain in place of a name) is a separate step (company-name-cleaner). It is not a spam fix.

## Formatting and Style Bans

- No em dashes
- No ALL CAPS
- No multiple exclamation marks
- No greeting prefix before the first name (no Hi, Hello, or Hey)
- No third-person company references like `[Company] offers` or `[Company] helps`
- No fake urgency, misleading subject lines, excessive links, or promotional formatting

## Safe Replacement Patterns

| Instead of | Use |
|---|---|
| `free consultation` | `open to a short conversation` |
| `free` (bare word, any context — sample, mock, review, etc.) | `complimentary` — NEVER `no cost` (also banned) |
| `special offer` | `what we're seeing in the market` |
| `act now` | `if relevant, happy to send details` |
| `guaranteed results` | `this may be relevant depending on your situation` |
| `click here` | `let me know and I can send it over` |
| `limited time` | `not sure if this is timely for you` |
| `increase revenue` | a precise business outcome like `help support liquidity` (only when true) |

## Final Check (Run on Every Output)

Before approving any cold email copy:

1. Scan the subject line for spam-trigger wording
2. Scan the body for banned or high-risk wording
3. Check for banned token variants (hyphenated, split, joined)
4. Leave company, brand and person names exactly as given (never a spam fix)
5. Verify formatting rules (no em dashes, no ALL CAPS, no multiple !, no greeting prefixes)
6. Rewrite any hype-heavy or pressure-heavy line into plain language
7. Remove fake urgency
8. Confirm email sounds like a credible real person, not a promotion

If ANY violation is found, rewrite the offending line and flag it in the output.

---

*Includes work by [GrowthEngineX (part of the word lists)](https://github.com/growthenginenowoslawski/coldoutboundskills). MIT License, copyright 2026.*
