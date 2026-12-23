#!/usr/bin/env python3
"""company-icp-classifier — classify companies for ICP fit from the company data we already
hold from the lead source, usually company data provider (primary evidence, pulled from LinkedIn), plus
the company's website text (secondary evidence that corroborates it).

One source that shows a fit is enough. Two agreeing sources raise confidence. On a
conflict, the company data wins and the row goes to a conflicts file for review.

Stages (each one is resumable and cached):
  1. scrape  — fetch the homepage plus up to N key pages (about, services, pricing,
               practice areas, shop...) for every domain. Local httpx, or the deployed
               Cloudflare Worker. Cloudflare Browser Run retries JS-only / blocked homepages.
  2. profile — the LLM writes a factual company profile from the company data + website
               text (summary, business model, specialties with focus level, evidence
               quotes). Rows with no usable website text are profiled from the company data
               alone (evidence_basis=company_data_only). Cached in the shared store.
  3. fit     — the LLM classifies the company against:
                 --target <config.json> / --target-text "..."  -> fit | not_fit | unclear
                 --icp-prompt <rubric.md> / --client <name>     -> the rubric's own tiers
               Rows with neither website text nor company data get verdict no_data.
  4. export  — <stem>_classified.csv (every input row + new columns), _fit.csv,
               _unclear.csv, _conflicts.csv (provider and website disagree — review),
               _no_website_data.csv (rows classified without website text), and a summary .md.

Keyword counts are evidence passed to the LLM, never the decision. Failed LLM rows are never cached, so a re-run retries them.

Usage:
  classify.py --input leads.csv --target ../targets/saas.json --limit 10
  classify.py --input firms.csv --target ../targets/bankruptcy-law-firm.json
  classify.py --input accts.csv --client acme
  classify.py --input accts.csv --client acme --target ../targets/saas.json
  classify.py --input leads.csv --target-text "B2B SaaS selling to HR teams" --company-data-source "Apollo"
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import hashlib
import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

csv.field_size_limit(10**8)

REPO = Path(__file__).resolve().parents[3]
SKILL = Path(__file__).resolve().parents[1]
STORE = REPO / "database" / "website-profiles"
PAGES_DB = STORE / "pages.jsonl"
PROFILES_DB = STORE / "profiles.jsonl"
FITS_DB = STORE / "fits.jsonl"

PROFILE_PROMPT = (SKILL / "prompts" / "profile.md").read_text()
FIT_PROMPT = (SKILL / "prompts" / "target_fit.md").read_text()
PROFILE_PROMPT_VERSION = "profile-v3"
FIT_PROMPT_VERSION = "target-fit-v3.1"

DEFAULT_MODEL = "moonshotai.kimi-k2.5"
DEFAULT_SOURCE = "company data provider"
# USD per 1M tokens (input, output). Bedrock on-demand.
PRICES = {
    "moonshotai.kimi-k2.5": (0.60, 3.00),
    "openai.gpt-oss-120b-1:0": (0.15, 0.60),
    "us.anthropic.claude-haiku-4-5-20251001-v1:0": (1.00, 5.00),
}

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/125.0 Safari/537.36")
FREEMAIL = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "icloud.com",
            "aol.com", "live.com", "me.com", "msn.com", "protonmail.com", "proton.me",
            "gmx.com", "ymail.com", "mail.com"}

# Page types worth reading, in priority order. Matched against link path + anchor text.
PAGE_HINTS = [
    ("about", ["about", "about-us", "who-we-are", "our-story", "company", "our-firm", "firm"]),
    ("services", ["services", "practice-areas", "practice-area", "practices", "what-we-do",
                  "solutions", "expertise", "capabilities", "areas-of-practice"]),
    ("product", ["product", "products", "platform", "features", "how-it-works"]),
    ("pricing", ["pricing", "plans", "price"]),
    ("shop", ["shop", "collections", "store", "catalog", "new-arrivals", "best-sellers"]),
    ("customers", ["industries", "who-we-serve", "customers", "clients", "case-studies",
                   "our-work", "work", "portfolio"]),
]
SKIP_EXT = re.compile(r"\.(pdf|jpe?g|png|gif|svg|webp|zip|mp4|mp3|docx?|xlsx?|pptx?)$", re.I)

# Business-model keyword packs. Counted as evidence for the LLM, never as a verdict.
KEYWORD_PACKS = {
    "saas": ["pricing", "free trial", "start free", "sign up", "log in", "login", "per month",
             "per user", "per seat", "api", "integrations", "dashboard", "book a demo",
             "request a demo", "subscription", "soc 2", "sso"],
    "ecommerce": ["add to cart", "add to bag", "shop now", "checkout", "free shipping",
                  "returns", "in stock", "sold out", "size guide", "cart", "klarna",
                  "afterpay", "shop all"],
    "agency": ["our work", "case studies", "clients", "brand strategy", "creative",
               "campaigns", "portfolio", "we help brands"],
    "law_firm": ["attorney", "attorneys", "lawyer", "law firm", "practice areas",
                 "free consultation", "esq", "legal services"],
    "services": ["consultation", "book a call", "get a quote", "our services", "contact us"],
}

# Company-data columns. Person-level columns are excluded: this classifies the COMPANY.
PERSON_COL = re.compile(r"^(first|last|full)_?name$|email|phone|mobile|^title$|job_?title|"
                        r"seniority|person_|contact_|linkedin_?(profile|url)$|^name$", re.I)
LONG_COL = re.compile(r"desc|about|summary|specialt|keyword|tagline|overview|tech", re.I)
OUTPUT_PREFIX = ("web_", "fit_", "icp_", "evidence_basis")

PAGE_CHARS = 9000          # max chars kept per page
HOME_CHARS = 7000          # homepage share of the profile input
PROFILE_INPUT_CHARS = 16000
FIT_EXCERPT_CHARS = 5000
THIN_TEXT = 400            # below this, the page is treated as JS-only / thin
MIN_WEB_TEXT = 80          # below this, there is no usable website text
# Confidence ceilings: two agreeing sources beat one; a conflict is weakest.
CONF_CAP = {"both_agree": 1.0, "company_data_only": 0.8, "website_only": 0.8, "conflict": 0.6,
            "neither": 0.6}
BANDS = {"fit": (70, 100), "unclear": (40, 69), "not_fit": (0, 39)}
DECISIVE = ("fit", "not_fit")


def combine_sources(res: dict, basis: str) -> dict:
    """Combine the per-source verdicts. The company data (provider) is primary: when it is
    decisive it sets the verdict, even against the website (flagged `conflict` for review).
    When it is not decisive, the website decides. One decisive source is enough; two
    agreeing sources are the only path to confidence above 0.8."""
    cdv = (res.get("company_data_verdict") or "no_evidence").strip()
    wv = (res.get("website_verdict") or "no_evidence").strip()
    if basis == "company_data_only":
        wv = "no_evidence"
    if basis == "website_only":
        cdv = "no_evidence"
    cds, ws = res.get("company_data_score"), res.get("website_score")
    if cdv in DECISIVE and wv in DECISIVE:
        verdict, agree = cdv, ("both_agree" if cdv == wv else "conflict")
        score = max(int(cds or 0), int(ws or 0)) if agree == "both_agree" else cds
    elif cdv in DECISIVE:
        verdict, agree, score = cdv, "company_data_only", cds
    elif wv in DECISIVE:
        verdict, agree, score = wv, "website_only", ws
    else:
        verdict, agree, score = "unclear", "neither", res.get("fit_score")
    lo, hi = BANDS[verdict]
    try:
        score = int(score if score not in (None, "") else res.get("fit_score") or lo)
    except (TypeError, ValueError):
        score = lo
    if res.get("verdict") != verdict:
        res["model_verdict"] = res.get("verdict")
    res.update({"verdict": verdict, "source_agreement": agree, "fit_score": max(lo, min(hi, score)),
                "company_data_verdict": cdv, "website_verdict": wv})
    res["confidence"] = min(float(res.get("confidence") or 0), CONF_CAP[agree])
    return res

_lock = threading.Lock()


# ── env ──────────────────────────────────────────────────────────────────────────
def load_env() -> None:
    env = REPO / ".env"
    if not env.exists():
        return
    for line in env.read_text(errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        os.environ.setdefault(k.strip(), v.strip())


load_env()
os.environ.setdefault("AWS_BEARER_TOKEN_BEDROCK", os.environ.get("BEDROCK_BEARER_TOKEN", ""))
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")


# ── helpers ──────────────────────────────────────────────────────────────────────
def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8", "ignore")).hexdigest()[:16]


def norm_domain(v: str) -> str:
    """Normalize a URL, domain, or email to a bare lowercase host (no www)."""
    v = (v or "").strip().lower()
    if not v:
        return ""
    if "@" in v and "/" not in v:
        v = v.split("@", 1)[1]
    if "://" not in v:
        v = "http://" + v
    try:
        host = urlparse(v).netloc or ""
    except ValueError:  # a malformed link on a scraped page ("Invalid IPv6 URL") must not stop the run
        return ""
    host = host.split(":")[0].strip(".")
    if host.startswith("www."):
        host = host[4:]
    return host if "." in host else ""


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:40] or "target"


def read_jsonl(path: Path) -> list[dict]:
    out = []
    if path.exists():
        with path.open(encoding="utf-8") as f:
            for ln in f:
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    out.append(json.loads(ln))
                except json.JSONDecodeError:
                    pass
    return out


def append_jsonl(path: Path, rec: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with _lock, path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def count_keywords(text: str, words: list[str]) -> dict[str, int]:
    low = text.lower()
    hits = {}
    for w in words:
        w = w.strip().lower()
        if not w:
            continue
        n = len(re.findall(r"(?<![a-z0-9])" + re.escape(w) + r"(?![a-z0-9])", low))
        if n:
            hits[w] = n
    return hits


# ── stage 1: scrape ──────────────────────────────────────────────────────────────
def html_to_lines(html: str) -> tuple[str, list[str]]:
    """Return (title, text lines) from HTML. Drops script/style/svg; keeps nav text."""
    from selectolax.parser import HTMLParser

    tree = HTMLParser(html or "")
    title = ""
    t = tree.css_first("title")
    if t:
        title = re.sub(r"\s+", " ", t.text() or "").strip()
    for tag in tree.css("script,style,noscript,svg,template,iframe"):
        tag.decompose()
    root = tree.body or tree.root
    raw = root.text(separator="\n") if root else ""
    lines = []
    for ln in raw.splitlines():
        ln = re.sub(r"\s+", " ", ln).strip()
        if ln:
            lines.append(ln)
    meta = tree.css_first('meta[name="description"]')
    if meta and meta.attributes.get("content"):
        lines.insert(0, "META DESCRIPTION: " + meta.attributes["content"].strip())
    return title, lines


def discover_links(html: str, base_url: str, extra_hints: list[str], max_links: int) -> list[str]:
    """Pick same-site links that look like about/services/pricing/shop pages."""
    from selectolax.parser import HTMLParser

    base_host = norm_domain(base_url)
    # us.shop.x.com and x.com are the same site. Keep 3 labels for two-part suffixes
    # (x.co.uk, x.com.au) so "co.uk" never matches every UK site.
    labels = base_host.split(".")
    two_part = len(labels) >= 3 and len(labels[-1]) == 2 and labels[-2] in (
        "co", "com", "org", "net", "ac", "gov", "edu", "ltd", "plc")
    base_root = ".".join(labels[-3:] if two_part else labels[-2:])
    hints = list(PAGE_HINTS)
    if extra_hints:
        hints.insert(0, ("target", [h.lower() for h in extra_hints]))
    scored: dict[str, int] = {}
    for a in HTMLParser(html or "").css("a"):
        href = (a.attributes.get("href") or "").strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        try:  # a malformed href (e.g. "http://[bad") raises ValueError; skip the link
            full = urljoin(base_url, href).split("#")[0].split("?")[0].rstrip("/")
            p = urlparse(full)
        except ValueError:
            continue
        host = norm_domain(full)
        if p.scheme not in ("http", "https") or not (host == base_host or host == base_root
                                                      or host.endswith("." + base_root)):
            continue
        path = p.path.lower()
        if not path or path == "/" or SKIP_EXT.search(path) or path.count("/") > 3:
            continue
        anchor = (a.text() or "").strip().lower()
        hay = path + " " + anchor
        for rank, (_, words) in enumerate(hints):
            if any(re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", hay) for w in words):
                prio = rank * 10 + path.count("/")
                if full not in scored or prio < scored[full]:
                    scored[full] = prio
                break
    # one page per hint group first, then fill by priority
    picked, groups_seen = [], set()
    for url, prio in sorted(scored.items(), key=lambda kv: kv[1]):
        g = prio // 10
        if g not in groups_seen:
            picked.append(url)
            groups_seen.add(g)
        if len(picked) >= max_links:
            return picked
    for url, _ in sorted(scored.items(), key=lambda kv: kv[1]):
        if url not in picked:
            picked.append(url)
        if len(picked) >= max_links:
            break
    return picked


_INSECURE = None


def _insecure_client():
    """Unverified-TLS client for public page reads only. Never send credentials on it."""
    global _INSECURE
    if _INSECURE is None:
        import httpx
        _INSECURE = httpx.AsyncClient(headers={"User-Agent": UA}, verify=False)
    return _INSECURE


async def fetch_html(client, url: str, fetcher: str) -> dict:
    """Fetch one URL. Returns {ok, status, final_url, html, error}."""
    try:
        if fetcher == "worker":
            w = os.environ.get("CLOUDFLARE_WORKER_URL", "").rstrip("/")
            key = os.environ.get("CLOUDFLARE_WORKER_KEY", "")
            r = await client.get(f"{w}/", params={"url": url, "format": "html",
                                                   "max_chars": 200000, "key": key},
                                 timeout=45.0)
            d = r.json()
            return {"ok": bool(d.get("ok")), "status": d.get("status", 0),
                    "final_url": d.get("final_url") or url, "html": d.get("html", ""),
                    "error": d.get("error", "")}
        try:
            r = await client.get(url, follow_redirects=True, timeout=25.0)
        except Exception as e:  # noqa: BLE001
            # Many small-business sites have broken TLS certs. Retry the public page once
            # through a separate client with no credentials. Credentialed calls
            # (Worker key, Cloudflare API token) always use the verified client.
            if "SSL" not in type(e).__name__ and "CERTIFICATE" not in str(e).upper():
                raise
            r = await _insecure_client().get(url, follow_redirects=True, timeout=25.0)
        ctype = r.headers.get("content-type", "")
        html = r.text if ("html" in ctype or not ctype) else ""
        return {"ok": r.is_success, "status": r.status_code, "final_url": str(r.url),
                "html": html, "error": ""}
    except Exception as e:  # noqa: BLE001 - every fetch error is recorded, not raised
        return {"ok": False, "status": 0, "final_url": url, "html": "",
                "error": f"{type(e).__name__}: {str(e)[:120]}"}


async def browser_run_markdown(client, url: str) -> str:
    acct = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
    tok = os.environ.get("CLOUDFLARE_API_TOKEN", "")
    if not acct or not tok:
        return ""
    for attempt in range(3):
        try:
            r = await client.post(
                f"https://api.cloudflare.com/client/v4/accounts/{acct}/browser-rendering/markdown",
                headers={"Authorization": f"Bearer {tok}"},
                json={"url": url, "gotoOptions": {"waitUntil": "networkidle2", "timeout": 45000}},
                timeout=90.0)
            if r.status_code == 429:
                await asyncio.sleep(3 * (attempt + 1))
                continue
            d = r.json()
            return (d.get("result") or "") if d.get("success") else ""
        except Exception:  # noqa: BLE001
            await asyncio.sleep(2)
    return ""


async def scrape_domain(client, domain: str, args, extra_hints: list[str]) -> dict:
    rec = {"domain": domain, "scraped_at": now(), "fetcher": args.fetcher, "pages": [],
           "home_status": 0, "final_url": "", "error": ""}
    home = None
    for cand in (f"https://{domain}", f"https://www.{domain}", f"http://{domain}"):
        home = await fetch_html(client, cand, args.fetcher)
        if home["ok"] and home["html"]:
            break
    rec["home_status"] = home["status"]
    rec["final_url"] = home["final_url"]
    rec["error"] = home["error"]
    if not (home["ok"] and home["html"]):
        # dead, blocked, or non-HTML. Browser Run can still render some of these.
        if args.browser_fallback and not is_dns_failure(rec):
            md = await browser_run_markdown(client, f"https://{domain}")
            if md.strip():
                rec["pages"].append({"url": f"https://{domain}", "source": "browser_run",
                                     "title": "", "text": md[:PAGE_CHARS]})
        return rec

    title, lines = html_to_lines(home["html"])
    home_text = "\n".join(lines)
    source = args.fetcher
    link_html, link_base = home["html"], home["final_url"]
    if len(home_text) < THIN_TEXT and args.browser_fallback:
        # Render the domain itself (not a checkout/geo redirect target) in a real browser.
        md = await browser_run_markdown(client, f"https://{domain}")
        if len(md) > len(home_text):
            home_text, source = md, "browser_run"
            # Feed the rendered page's markdown links to discovery as anchors.
            link_html = "".join(f'<a href="{u}">{t}</a>' for t, u in
                                re.findall(r"\[([^\]]*)\]\((https?://[^)\s]+)\)", md))
            link_base = f"https://{domain}"
    rec["pages"].append({"url": home["final_url"], "source": source, "title": title,
                         "text": home_text[:PAGE_CHARS]})

    links = discover_links(link_html, link_base, extra_hints, args.max_pages - 1)
    results = await asyncio.gather(*[fetch_html(client, u, args.fetcher) for u in links])
    for u, res in zip(links, results):
        if not (res["ok"] and res["html"]):
            continue
        t, ls = html_to_lines(res["html"])
        rec["pages"].append({"url": res["final_url"], "source": args.fetcher, "title": t,
                             "text": "\n".join(ls)[:PAGE_CHARS]})
    return rec


async def run_scrape(domains: list[str], args, extra_hints: list[str], cache: dict) -> None:
    import httpx

    todo = []
    for d in domains:
        c = cache.get(d)
        if c is None or args.refresh_scrape:
            todo.append(d)
        elif set(extra_hints) - set(c.get("hints", [])) and combined_text(c):
            todo.append(d)  # this run's target wants pages the cached scrape never looked for
        elif (args.browser_fallback and not c.get("browser_fallback") and not is_dns_failure(c)
              and len(combined_text(c)) < THIN_TEXT + 60):
            todo.append(d)  # thin/blocked scrape from a run without Browser Run — retry with it
        elif not combined_text(c) and c.get("attempts", 1) < 2:
            todo.append(d)  # retry an empty scrape once more before accepting it
    if not todo:
        log(f"scrape: all {len(domains)} domains cached")
        return
    log(f"scrape: {len(todo)} to fetch ({len(domains) - len(todo)} cached), "
        f"fetcher={args.fetcher}, browser_fallback={args.browser_fallback}, "
        f"max_pages={args.max_pages}")
    sem = asyncio.Semaphore(args.scrape_concurrency)
    limits = httpx.Limits(max_connections=args.scrape_concurrency * 4,
                          max_keepalive_connections=20)
    done = [0]
    t0 = time.time()
    async with httpx.AsyncClient(headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9",
                                          "Accept": "text/html,application/xhtml+xml"},
                                 http2=args.http2, limits=limits) as client:
        async def one(d):
            async with sem:
                rec = await scrape_domain(client, d, args, extra_hints)
            prev = cache.get(d)
            rec["attempts"] = (prev.get("attempts", 1) + 1) if prev and not args.refresh_scrape else 1
            rec["hints"] = sorted(set(extra_hints) | set((prev or {}).get("hints", [])))
            rec["browser_fallback"] = args.browser_fallback
            append_jsonl(PAGES_DB, rec)
            cache[d] = rec
            done[0] += 1
            if done[0] % 25 == 0 or done[0] == len(todo):
                log(f"  scraped {done[0]}/{len(todo)}  ({done[0] / (time.time() - t0):.1f}/s)")
        await asyncio.gather(*[one(d) for d in todo])


def combined_text(rec: dict, limit: int = PROFILE_INPUT_CHARS) -> str:
    """Join pages, drop lines repeated across pages (menus, footers), cap length."""
    if not rec or not rec.get("pages"):
        return ""
    seen, parts, total = set(), [], 0
    for i, p in enumerate(rec["pages"]):
        keep = []
        for ln in (p.get("text") or "").splitlines():
            k = ln.strip().lower()
            if not k or k in seen:
                continue
            seen.add(k)
            keep.append(ln.strip())
        body = "\n".join(keep)
        if i == 0:
            body = body[:HOME_CHARS]
        if not body:
            continue
        chunk = f"=== PAGE: {p.get('url', '')} ===\n{body}\n"
        if total + len(chunk) > limit:
            chunk = chunk[: max(0, limit - total)]
        parts.append(chunk)
        total += len(chunk)
        if total >= limit:
            break
    return "\n".join(parts).strip()


DNS_DEAD = ("nodename nor servname", "name or service not known", "getaddrinfo",
            "no address associated", "nxdomain", "name resolution")


def is_dns_failure(rec: dict) -> bool:
    return bool(rec) and rec.get("home_status", 0) == 0 and any(
        s in (rec.get("error") or "").lower() for s in DNS_DEAD)


def web_text_usable(text: str) -> bool:
    return len(text) >= MIN_WEB_TEXT


def fetch_problem(rec: dict, text: str) -> tuple[str, str]:
    """(site_status, human reason) for a domain whose website text is unusable.

    Only a DNS failure proves there is no website. A 4xx/5xx or a connection error is
    'blocked'; a 200 with almost no text (JS-only, geo-redirect, bot wall) is
    'thin_content'. Neither is ever treated as evidence against the company."""
    if web_text_usable(text):
        return "", ""
    if not rec:
        return "dead_or_error", "not scraped"
    status, err = rec.get("home_status", 0), rec.get("error", "")
    if is_dns_failure(rec):
        return "dead_or_error", "domain does not resolve (DNS failure)"
    if status == 0:
        return "blocked", f"connection error: {err[:80]}"
    if status >= 400:
        return "blocked", f"HTTP {status} (blocked or error page)"
    if rec.get("pages"):
        return "thin_content", "page returned almost no text (JS-only, redirect, or bot wall)"
    return "blocked", "no HTML returned"


# ── company data (secondary evidence) ────────────────────────────────────────────
def company_data(row: dict, domain_col: str, only_cols: list[str] | None) -> dict:
    """Company-level fields from the lead row. Person columns are excluded."""
    out = {}
    for k, v in row.items():
        if not k or k == domain_col or k.startswith(OUTPUT_PREFIX):
            continue
        if only_cols and k not in only_cols:
            continue
        if not only_cols and PERSON_COL.search(k):
            continue
        v = (v or "").strip()
        if not v or v.lower() in ("null", "none", "nan", "n/a", "unknown", "[]", "{}"):
            continue
        out[k] = v[:2000] if LONG_COL.search(k) else v[:300]
        if len(out) >= 40:
            break
    return out


def company_data_usable(cd: dict) -> bool:
    """True when the company data can support a classification on its own:
    a description-like field, or 3+ fields beyond the company name."""
    if any(LONG_COL.search(k) and len(v) >= 40 for k, v in cd.items()):
        return True
    return len([k for k in cd if "name" not in k.lower()]) >= 3


def evidence_basis(text: str, cd: dict) -> str:
    web, comp = web_text_usable(text), company_data_usable(cd)
    if comp and web:
        return "company_data_and_website"
    if comp:
        return "company_data_only"
    if web:
        return "website_only"
    return "none"


# ── Bedrock ──────────────────────────────────────────────────────────────────────
class LLM:
    """AWS Bedrock converse client."""

    def __init__(self, model: str, workers: int):
        self.model = model
        import boto3
        from botocore.config import Config

        self.client = boto3.client(
            "bedrock-runtime", region_name=os.environ["AWS_DEFAULT_REGION"],
            config=Config(retries={"max_attempts": 1, "mode": "standard"}, read_timeout=120,
                          connect_timeout=10, max_pool_connections=max(workers, 10)))
        self.tokens_in = 0
        self.tokens_out = 0
        self.throttles = 0

    def call(self, system: str, user: str, tool: dict, max_tokens: int = 1500) -> dict:
        """One forced-tool call with retries. Raises after the last attempt."""
        name = tool["toolSpec"]["name"]
        last = None
        for attempt in range(6):
            try:
                r = self.client.converse(
                    modelId=self.model, system=[{"text": system}],
                    messages=[{"role": "user", "content": [{"text": user}]}],
                    toolConfig={"tools": [tool], "toolChoice": {"tool": {"name": name}}},
                    inferenceConfig={"maxTokens": max_tokens, "temperature": 0})
                u = r.get("usage", {})
                with _lock:
                    self.tokens_in += u.get("inputTokens", 0)
                    self.tokens_out += u.get("outputTokens", 0)
                for b in r["output"]["message"]["content"]:
                    if "toolUse" in b:
                        return dict(b["toolUse"]["input"])
                raise ValueError("model returned no toolUse block")
            except Exception as e:  # noqa: BLE001
                last = e
                s = f"{type(e).__name__} {e}"
                if "Throttl" in s or "TooManyRequests" in s or "ServiceUnavailable" in s:
                    with _lock:
                        self.throttles += 1
                    time.sleep(min(2 ** attempt, 30))
                else:
                    time.sleep(1.5)
        raise RuntimeError(f"{type(last).__name__}: {str(last)[:160]}")

    def cost(self) -> float:
        pin, pout = PRICES.get(self.model, (0.60, 3.00))
        return self.tokens_in / 1e6 * pin + self.tokens_out / 1e6 * pout


PROFILE_TOOL = {"toolSpec": {"name": "record_profile", "description": "Record the company profile.",
  "inputSchema": {"json": {"type": "object", "properties": {
    "profile_basis": {"type": "string", "enum": ["company_data_and_website", "company_data_only",
                                                 "website_only"]},
    "site_status": {"type": "string", "enum": ["live", "thin_content", "parked_or_for_sale",
                                               "dead_or_error", "blocked", "redirected_elsewhere"]},
    "company_name_on_site": {"type": "string"},
    "summary": {"type": "string"},
    "business_model": {"type": "string"},
    "business_model_detail": {"type": "string"},
    "primary_offering": {"type": "string"},
    "customer_type": {"type": "string", "enum": ["b2b", "b2c", "both", "unknown"]},
    "target_customers": {"type": "string"},
    "industries_served": {"type": "array", "items": {"type": "string"}},
    "specialties": {"type": "array", "items": {"type": "object", "properties": {
        "specialty": {"type": "string"},
        "focus": {"type": "string", "enum": ["primary", "major", "one_of_several", "mentioned_only"]}},
        "required": ["specialty", "focus"]}},
    "sells_online": {"type": "boolean"},
    "has_pricing_page": {"type": "boolean"},
    "has_signup_or_login": {"type": "boolean"},
    "location_hq": {"type": "string"},
    "evidence_quotes": {"type": "array", "items": {"type": "string"}},
    "data_conflicts": {"type": "string"},
    "data_gaps": {"type": "string"},
    "confidence": {"type": "number"}},
    "required": ["profile_basis", "site_status", "summary", "business_model", "specialties",
                 "evidence_quotes", "confidence"]}}}}

FIT_TOOL = {"toolSpec": {"name": "record_fit", "description": "Record the target-fit verdict.",
  "inputSchema": {"json": {"type": "object", "properties": {
    "company_data_verdict": {"type": "string", "enum": ["fit", "not_fit", "unclear", "no_evidence"]},
    "company_data_score": {"type": "integer"},
    "website_verdict": {"type": "string", "enum": ["fit", "not_fit", "unclear", "no_evidence"]},
    "website_score": {"type": "integer"},
    "verdict": {"type": "string", "enum": ["fit", "not_fit", "unclear"]},
    "source_agreement": {"type": "string", "enum": ["both_agree", "company_data_only",
                                                    "website_only", "conflict", "neither"]},
    "fit_score": {"type": "integer"},
    "confidence": {"type": "number"},
    "focus_level": {"type": "string"},
    "entity_type_observed": {"type": "string"},
    "matched_criteria": {"type": "array", "items": {"type": "string"}},
    "failed_criteria": {"type": "array", "items": {"type": "string"}},
    "near_miss_type": {"type": "string"},
    "evidence_quotes": {"type": "array", "items": {"type": "string"}},
    "reason": {"type": "string"}},
    "required": ["company_data_verdict", "website_verdict", "verdict", "fit_score", "confidence",
                 "source_agreement", "focus_level", "reason"]}}}}

RUBRIC_TOOL = {"toolSpec": {"name": "record_verdict",
  "description": "Record the ICP verdict. Put the exact JSON object that your OUTPUT "
                 "section defines inside `result`.",
  "inputSchema": {"json": {"type": "object", "properties": {
    "result": {"type": "object", "description": "The exact JSON object from the OUTPUT section."}},
    "required": ["result"]}}}}


# ── stage 2: profile ─────────────────────────────────────────────────────────────
def none_profile(site_status: str, problem: str) -> dict:
    """Deterministic profile when there is no website text AND no usable company data."""
    return {"profile_basis": "none", "site_status": site_status or "dead_or_error",
            "summary": "No readable website text and no company data — nothing to profile.",
            "business_model": "unknown", "specialties": [], "evidence_quotes": [],
            "confidence": 0.0, "data_gaps": problem}


def profile_user_msg(domain, page_rec, text, cd, source, problem) -> str:
    meta = {"http_status": (page_rec or {}).get("home_status"),
            "final_url": (page_rec or {}).get("final_url"),
            "pages_read": len((page_rec or {}).get("pages", [])), "chars_read": len(text),
            "fetch_problem": problem or None}
    words = [w for pack in KEYWORD_PACKS.values() for w in pack]
    return "\n".join([
        f"Based on this company data from {source} (primary) and this website text "
        "(secondary), write the company profile.",
        "",
        f"domain: {domain}",
        f"company_data_source: {source}",
        f"fetch_meta: {json.dumps(meta)}",
        f"keyword_hits: {json.dumps(count_keywords(text, words)) if text else '{}'}",
        "",
        f"=== COMPANY DATA (primary, from {source}) ===",
        json.dumps(cd, ensure_ascii=False, indent=1) if cd else "(none)",
        "",
        "=== WEBSITE TEXT (secondary, our scrape of the company site) ===",
        text if text else f"(no usable website text — {problem})",
    ])


def profile_key(d, text, cd, source, model) -> str:
    return sha("|".join([d, text, json.dumps(cd, sort_keys=True), source,
                         PROFILE_PROMPT_VERSION, model]))


def run_profiles(domains, pages, cd_by_domain, llm: LLM, args, profiles: dict) -> None:
    todo = []
    for d in domains:
        text = combined_text(pages.get(d, {}))
        cd = cd_by_domain.get(d, {})
        key = profile_key(d, text, cd, args.company_data_source, args.model)
        cur = profiles.get(d)
        if cur and cur.get("key") == key and not args.refresh_profile:
            continue
        todo.append((d, text, key))
    if not todo:
        log(f"profile: all {len(domains)} domains cached")
        return
    log(f"profile: {len(todo)} to profile on {args.model} ({args.workers} workers)")
    errs = []

    def work(item):
        d, text, key = item
        cd = cd_by_domain.get(d, {})
        pr = pages.get(d, {})
        status, problem = fetch_problem(pr, text)
        basis = evidence_basis(text, cd)
        if basis == "none":
            prof, model = none_profile(status, problem), "none"
        else:
            user = profile_user_msg(d, pr, text if basis != "company_data_only" else "", cd,
                                    args.company_data_source, problem)
            prof, model = llm.call(PROFILE_PROMPT, user, PROFILE_TOOL, max_tokens=1800), args.model
            prof["profile_basis"] = basis          # computed, not model-chosen
            if basis == "company_data_only":
                prof["site_status"] = status       # the model cannot see the site
            if basis != "company_data_and_website":  # one source: 0.8 ceiling
                prof["confidence"] = min(float(prof.get("confidence") or 0), 0.8)
            if prof.get("data_conflicts") and basis == "company_data_and_website":
                prof["confidence"] = min(float(prof.get("confidence") or 0), 0.6)
        prof["fetch_problem"] = problem
        return {"domain": d, "key": key, "profiled_at": now(), "model": model,
                "prompt_version": PROFILE_PROMPT_VERSION, "profile": prof}

    run_pool(todo, work, args.workers, "profile",
             on_ok=lambda rec: (append_jsonl(PROFILES_DB, rec), profiles.__setitem__(rec["domain"], rec)),
             errs=errs)
    if errs:
        log(f"profile: {len(errs)} failed (not cached, re-run to retry): {errs[:5]}")


# ── stage 3: fit ─────────────────────────────────────────────────────────────────
def load_target(path: str | None, text: str | None) -> dict | None:
    if path:
        t = json.loads(Path(path).read_text())
    elif text:
        t = {"name": slug(text), "description": text}
    else:
        return None
    t.setdefault("name", Path(path).stem if path else "target")
    t.setdefault("description", t.get("definition", ""))
    t.setdefault("target_specialty", "")
    t.setdefault("must_be", [])
    t.setdefault("focus_required", "primary_or_major" if t["target_specialty"] else "any_mention")
    t.setdefault("pass_if", [])
    t.setdefault("fail_if", [])
    t.setdefault("near_misses", [])
    t.setdefault("evidence_keywords", [])
    t.setdefault("page_hints", [])
    t.setdefault("min_score", 70)
    return t


def resolve_client_prompt(client: str) -> Path:
    """Highest-versioned general rubric: icp-scoring-prompt(-vN[.N]).md. Descriptor
    variants (e.g. -v2.4-company-hiring-signal) must be passed with --icp-prompt."""
    ctx = REPO / "clients" / client / "context"
    if not ctx.is_dir():
        sys.exit(f"no client context folder: {ctx}")
    best, best_v = None, None
    variants = []
    for f in ctx.glob("icp-scoring-prompt*.md"):
        m = re.fullmatch(r"icp-scoring-prompt(?:-v(\d+(?:\.\d+)*))?\.md", f.name)
        if not m:
            variants.append(f.name)
            continue
        v = tuple(int(x) for x in (m.group(1) or "1").split("."))
        if best_v is None or v > best_v:
            best, best_v = f, v
    if not best:
        sys.exit(f"no icp-scoring-prompt*.md in {ctx}")
    log(f"rubric: {best.relative_to(REPO)} (v{'.'.join(map(str, best_v))})"
        + (f" — variants not auto-picked: {', '.join(sorted(variants))}" if variants else ""))
    return best


def fit_user_msg(target, prof, text, cd, source, basis) -> str:
    public_target = {k: target[k] for k in ("name", "description", "target_specialty", "must_be",
                                            "focus_required", "pass_if", "fail_if", "near_misses")}
    hay = text + "\n" + " ".join(cd.values())
    return "\n".join([
        f"Based on this company data from {source} (primary) and this website text "
        "(secondary), classify this company against the target.",
        "",
        f"target: {json.dumps(public_target, ensure_ascii=False)}",
        f"evidence_basis: {basis}",
        f"profile: {json.dumps(prof, ensure_ascii=False)}",
        f"keyword_hits: {json.dumps(count_keywords(hay, target['evidence_keywords']))}",
        "",
        f"=== COMPANY DATA (primary, from {source}) ===",
        json.dumps(cd, ensure_ascii=False, indent=1) if cd else "(none)",
        "",
        "=== WEBSITE TEXT (secondary, our scrape of the company site) ===",
        text[:FIT_EXCERPT_CHARS] if basis not in ("company_data_only", "none") else
        f"(no usable website text — {prof.get('fetch_problem', '')})",
    ])


def rubric_user_msg(domain, prof, text, cd, source, basis) -> str:
    specs = "; ".join(f"{s.get('specialty')} ({s.get('focus')})" for s in prof.get("specialties", []))
    name = (cd.get("company_name") or cd.get("company") or prof.get("company_name_on_site") or "")
    about = " ".join(x for x in [
        prof.get("summary", ""),
        f"Primary offering: {prof.get('primary_offering')}." if prof.get("primary_offering") else "",
        f"Customers: {prof.get('target_customers')}." if prof.get("target_customers") else ""] if x)
    lines = [
        f"Based on this company data from {source} (primary) and this website text (secondary), "
        "what is the ICP classification for this company? Score it with your instructions.",
        f"The {source} data is the more accurate source (pulled from the company's LinkedIn); on "
        "a conflict, follow it. The website confirms it and adds detail. One source is enough to "
        "score; two agreeing sources should raise your confidence.",
        "",
        f"company_name: {name}",
        f"domain: {domain}",
        f"evidence_basis: {basis}",
        "",
        f"=== COMPANY DATA (primary — from {source}) ===",
    ]
    lines += [f"{k}: {v}" for k, v in cd.items()] or ["(none)"]
    lines += [
        "",
        "=== WEBSITE DATA (secondary — our scrape and profile of the company site) ===",
        f"website_profile_summary: {about}",
        f"website_specialties: {specs or 'unknown'}",
        f"website_business_model: {prof.get('business_model_detail') or prof.get('business_model') or 'unknown'}",
        f"website_site_status: {prof.get('site_status')}",
        f"website_vs_company_data_conflicts: {prof.get('data_conflicts') or 'none'}",
        f"evidence_quotes: {json.dumps(prof.get('evidence_quotes', []), ensure_ascii=False)}",
        "website_text_excerpt:",
        text[:3500] if basis not in ("company_data_only", "none") else
        f"(no usable website text — {prof.get('fetch_problem', '')})",
        "",
        "Call record_verdict and put the exact JSON object from your OUTPUT section in `result`.",
    ]
    return "\n".join(lines)


def normalize_rubric(raw: dict) -> dict:
    r = raw.get("result", raw) if isinstance(raw, dict) else {}
    if isinstance(r, str):
        try:
            r = json.loads(r)
        except json.JSONDecodeError:
            r = {}

    def pick(*ks):
        for k in ks:
            if k in r and r[k] is not None:
                return r[k]
        return None
    return {"qualified": pick("qualified", "icp_pass"), "tier": pick("tier", "icp_tier"),
            "score": pick("score", "icp_score"), "confidence": pick("confidence"),
            "reason": pick("reason", "icp_reason"), "disqualifier": pick("disqualifier"),
            "signals": pick("signals"), "friction_flags": pick("friction_flags"), "raw": r}


def rubric_label(rubric_path: Path) -> str:
    try:
        return str(rubric_path.relative_to(REPO))
    except ValueError:
        return str(rubric_path)


def run_fits(domains, pages, profiles, cd_by_domain, llm, args, fits: dict,
             targets: list[dict], rubric_path: Path | None) -> None:
    jobs = []
    rubric_text = rubric_path.read_text() if rubric_path else ""
    for d in domains:
        prof_rec = profiles.get(d)
        if not prof_rec:
            continue
        text = combined_text(pages.get(d, {}))
        for t in targets:
            key = sha("|".join([d, prof_rec["key"], json.dumps(t, sort_keys=True),
                                FIT_PROMPT_VERSION, args.model]))
            if key not in fits or args.refresh_fit:
                jobs.append(("target", d, t, key, text))
        if rubric_path:
            key = sha("|".join([d, prof_rec["key"], sha(rubric_text), args.model, "rubric-v3"]))
            if key not in fits or args.refresh_fit:
                jobs.append(("rubric", d, None, key, text))
    if not jobs:
        log("fit: all verdicts cached")
        return
    log(f"fit: {len(jobs)} verdicts to compute on {args.model}")
    errs = []

    def work(job):
        kind, d, t, key, text = job
        prof = profiles[d]["profile"]
        cd = cd_by_domain.get(d, {})
        basis = prof.get("profile_basis") or evidence_basis(text, cd)
        src = args.company_data_source
        if kind == "target":
            if basis == "none":
                res = {"verdict": "no_data", "fit_score": "", "confidence": 0, "focus_level": "n/a",
                       "source_agreement": "none", "near_miss_type": "none",
                       "reason": f"No website text ({prof.get('fetch_problem', '')}) and no company data."}
                model = "none"
            else:
                res = llm.call(FIT_PROMPT, fit_user_msg(t, prof, text, cd, src, basis), FIT_TOOL, 1200)
                model = args.model
                res = combine_sources(res, basis)   # provider-primary rule, enforced in code
                if res.get("verdict") == "fit" and int(res.get("fit_score") or 0) < t["min_score"]:
                    res["verdict"] = "unclear"
                    res["reason"] = (res.get("reason", "") + f" [downgraded: score below min_score "
                                     f"{t['min_score']}]").strip()
            return {"key": key, "kind": "target", "domain": d, "target": t["name"],
                    "model": model, "at": now(), "evidence_basis": basis, "result": res}
        if basis == "none":
            res = {"qualified": None, "tier": "no_data", "score": "", "confidence": 0,
                   "reason": f"No website text ({prof.get('fetch_problem', '')}) and no company data.",
                   "raw": {}}
            model = "none"
        else:
            raw = llm.call(rubric_text, rubric_user_msg(d, prof, text, cd, src, basis), RUBRIC_TOOL, 1500)
            res, model = normalize_rubric(raw), args.model
            # same ceilings as the target path: one source 0.8, a provider-vs-website conflict 0.6
            cap = 0.6 if prof.get("data_conflicts") and basis == "company_data_and_website" else (
                0.8 if basis in ("company_data_only", "website_only") else 1.0)
            try:
                if res.get("confidence") is not None:
                    res["confidence"] = min(float(res["confidence"]), cap)
            except (TypeError, ValueError):
                pass
        return {"key": key, "kind": "rubric", "domain": d, "rubric": rubric_label(rubric_path),
                "model": model, "at": now(), "evidence_basis": basis, "result": res}

    run_pool(jobs, work, args.workers, "fit",
             on_ok=lambda rec: (append_jsonl(FITS_DB, rec), fits.__setitem__(rec["key"], rec)),
             errs=errs)
    if errs:
        log(f"fit: {len(errs)} failed (not cached, re-run to retry): {errs[:5]}")


def run_pool(items, work, workers, label, on_ok, errs) -> None:
    t0, n = time.time(), 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(work, it): it for it in items}
        for f in as_completed(futs):
            n += 1
            try:
                on_ok(f.result())
            except Exception as e:  # noqa: BLE001 - failures are reported, never cached
                it = futs[f]
                name = next((x for x in it if isinstance(x, str) and "." in x), str(it[0]))
                errs.append(f"{name}: {str(e)[:80]}")
            if n % 25 == 0 or n == len(items):
                log(f"  {label} {n}/{len(items)}  ({n / max(time.time() - t0, 0.01):.1f}/s)")


# ── stage 4: export ──────────────────────────────────────────────────────────────
def export(rows, fieldnames, domain_of_row, pages, profiles, fits, targets, rubric_path,
           args, out_dir: Path, stem: str, llm: LLM | None) -> None:
    multi = len(targets) > 1
    prefix = {t["name"]: (f"fit_{slug(t['name'])}_" if multi else "fit_") for t in targets}
    new_cols = ["evidence_basis", "web_domain", "web_site_status", "web_fetch_problem",
                "web_pages_read", "web_summary", "web_business_model", "web_business_model_detail",
                "web_primary_offering", "web_customer_type", "web_target_customers",
                "web_industries_served", "web_specialties", "web_sells_online", "web_evidence",
                "web_data_conflicts", "web_profile_confidence", "web_profiled_at"]
    for t in targets:
        p = prefix[t["name"]]
        new_cols += [p + c for c in ("verdict", "score", "confidence", "source_agreement",
                                     "company_data_verdict", "website_verdict", "focus_level",
                                     "entity_type", "near_miss", "reason", "evidence",
                                     "failed_criteria")]
    if rubric_path:
        new_cols += ["icp_rubric", "icp_qualified", "icp_tier", "icp_score", "icp_confidence",
                     "icp_reason", "icp_disqualifier", "icp_signals", "icp_friction_flags",
                     "icp_raw"]
    # latest fit per (domain, target|rubric) whose profile key matches the current profile
    fits_by = {}
    for rec in fits.values():
        fits_by[(rec["domain"], rec.get("target") or ("rubric:" + rec.get("rubric", "")))] = rec
    rlabel = "rubric:" + rubric_label(rubric_path) if rubric_path else ""

    def join(v):
        return "; ".join(v) if isinstance(v, list) else (v or "")

    out_rows = []
    stats = {"basis": {}, "site": {}, "model": {}, "verdicts": {t["name"]: {} for t in targets},
             "tiers": {}}
    for row in rows:
        d = domain_of_row(row)
        o = {k: row.get(k, "") for k in fieldnames}
        prof_rec = profiles.get(d)
        prof = prof_rec["profile"] if prof_rec else {}
        pr = pages.get(d, {})
        basis = prof.get("profile_basis", "" if d else "none")
        o.update({
            "evidence_basis": basis or ("none" if not d else "unprofiled"),
            "web_domain": d,
            "web_site_status": prof.get("site_status", "" if d else "no_domain"),
            "web_fetch_problem": prof.get("fetch_problem", "" if d else "no domain on the row"),
            "web_pages_read": len(pr.get("pages", [])) if pr else 0,
            "web_summary": prof.get("summary", ""),
            "web_business_model": prof.get("business_model", ""),
            "web_business_model_detail": prof.get("business_model_detail", ""),
            "web_primary_offering": prof.get("primary_offering", ""),
            "web_customer_type": prof.get("customer_type", ""),
            "web_target_customers": prof.get("target_customers", ""),
            "web_industries_served": join(prof.get("industries_served")),
            "web_specialties": "; ".join(f"{s.get('specialty')} [{s.get('focus')}]"
                                         for s in prof.get("specialties", []) or []),
            "web_sells_online": prof.get("sells_online", ""),
            "web_evidence": " | ".join(prof.get("evidence_quotes", []) or []),
            "web_data_conflicts": prof.get("data_conflicts", ""),
            "web_profile_confidence": prof.get("confidence", ""),
            "web_profiled_at": prof_rec.get("profiled_at", "") if prof_rec else "",
        })
        for bucket, val in (("basis", o["evidence_basis"]), ("site", o["web_site_status"] or "unprofiled"),
                            ("model", o["web_business_model"] or "unknown")):
            stats[bucket][val] = stats[bucket].get(val, 0) + 1
        for t in targets:
            p = prefix[t["name"]]
            rec = fits_by.get((d, t["name"]))
            r = rec["result"] if rec else {}
            v = r.get("verdict", "" if d else "no_data")
            o.update({p + "verdict": v, p + "score": r.get("fit_score", ""),
                      p + "confidence": r.get("confidence", ""),
                      p + "source_agreement": r.get("source_agreement", ""),
                      p + "company_data_verdict": r.get("company_data_verdict", ""),
                      p + "website_verdict": r.get("website_verdict", ""),
                      p + "focus_level": r.get("focus_level", ""),
                      p + "entity_type": r.get("entity_type_observed", ""),
                      p + "near_miss": r.get("near_miss_type", ""),
                      p + "reason": r.get("reason", "" if d else "no domain on the row"),
                      p + "evidence": " | ".join(r.get("evidence_quotes", []) or []),
                      p + "failed_criteria": join(r.get("failed_criteria"))})
            stats["verdicts"][t["name"]][v or "unscored"] = stats["verdicts"][t["name"]].get(v or "unscored", 0) + 1
        if rubric_path:
            rec = fits_by.get((d, rlabel))
            r = rec["result"] if rec else {}
            o.update({"icp_rubric": rubric_path.name, "icp_qualified": r.get("qualified", ""),
                      "icp_tier": r.get("tier", "" if d else "no_data"), "icp_score": r.get("score", ""),
                      "icp_confidence": r.get("confidence", ""), "icp_reason": r.get("reason", ""),
                      "icp_disqualifier": r.get("disqualifier", "") or "",
                      "icp_signals": join(r.get("signals")),
                      "icp_friction_flags": join(r.get("friction_flags")),
                      "icp_raw": json.dumps(r.get("raw", {}), ensure_ascii=False) if r else ""})
            tier = str(o["icp_tier"] or "unscored")
            stats["tiers"][tier] = stats["tiers"].get(tier, 0) + 1
        out_rows.append(o)

    out_dir.mkdir(parents=True, exist_ok=True)
    cols = list(fieldnames) + [c for c in new_cols if c not in fieldnames]
    main = out_dir / f"{stem}_classified.csv"
    write_csv(main, cols, out_rows)
    written = [(main, len(out_rows))]
    no_web = [r for r in out_rows if r["evidence_basis"] in ("company_data_only", "none", "unprofiled")]
    nw = out_dir / f"{stem}_no_website_data.csv"
    write_csv(nw, cols, no_web)
    written.append((nw, len(no_web)))
    if targets:
        p = prefix[targets[0]["name"]]
        for label in ("fit", "unclear"):
            sub = [r for r in out_rows if r.get(p + "verdict") == label]
            fp = out_dir / f"{stem}_{label}.csv"
            write_csv(fp, cols, sub)
            written.append((fp, len(sub)))
    # provider and website disagree: the verdict follows the company data, but a person reviews it
    conflicts = [r for r in out_rows if r.get("web_data_conflicts")
                 or any(r.get(prefix[t["name"]] + "source_agreement") == "conflict" for t in targets)]
    cf = out_dir / f"{stem}_conflicts.csv"
    write_csv(cf, cols, conflicts)
    written.append((cf, len(conflicts)))
    for t in targets:
        for r in out_rows:
            a = r.get(prefix[t["name"]] + "source_agreement") or "n/a"
            stats.setdefault("agree", {})[a] = stats.setdefault("agree", {}).get(a, 0) + 1

    def section(title, d):
        return ["", title, *[f"- {k}: {v}" for k, v in sorted(d.items(), key=lambda kv: -kv[1])]]
    md = [f"# Company ICP classification — {stem}", "", f"- Run at: {now()}",
          f"- Rows: {len(out_rows)}  ·  unique domains: {len({r['web_domain'] for r in out_rows if r['web_domain']})}",
          f"- Model: {args.model}  ·  company data source: {args.company_data_source}"]
    if llm:
        md.append(f"- LLM tokens this run: {llm.tokens_in:,} in / {llm.tokens_out:,} out ≈ ${llm.cost():.2f}"
                  f"  ·  throttles: {llm.throttles}")
    md += section("## Evidence basis (company_data_only + none = the no-website-data list)", stats["basis"])
    md += section("## Site status", stats["site"])
    md += section("## Business model", stats["model"])
    for t in targets:
        md += section(f"## Target: {t['name']}  (focus_required={t['focus_required']})",
                      stats["verdicts"][t["name"]])
    if stats.get("agree"):
        md += section("## Source agreement (both_agree = most certain; conflict = follows the company data, review)",
                      stats["agree"])
    if rubric_path:
        md += section(f"## Client rubric: {rubric_label(rubric_path)}", stats["tiers"])
    md += ["", "## Files", *[f"- `{p}` ({n} rows)" for p, n in written],
           f"- Shared store: `{STORE.relative_to(REPO)}/` (pages, profiles, fits — reused by every run)"]
    summ = out_dir / f"{stem}_summary.md"
    summ.write_text("\n".join(md) + "\n")
    print("\n".join(md))


def write_csv(path: Path, cols, rows) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


# ── main ─────────────────────────────────────────────────────────────────────────
def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def load_input(args):
    p = Path(args.input)
    if p.suffix.lower() == ".csv":
        with p.open(newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            fieldnames = list(reader.fieldnames or [])
            rows = list(reader)
    else:
        fieldnames = ["domain"]
        rows = [{"domain": ln.strip()} for ln in p.read_text().splitlines()
                if ln.strip() and not ln.startswith("#")]
    col = args.domain_col
    if not col:
        lower = {c.lower(): c for c in fieldnames}
        for cand in ("company_domain", "domain", "website", "company_website", "url",
                     "company_url", "website_url", "site"):
            if cand in lower:
                col = lower[cand]
                break
    email_col = next((c for c in fieldnames if c.lower() in ("email", "work_email", "email_address")), None)
    if not col and not email_col:
        sys.exit(f"no domain/website/url column found; pass --domain-col. headers: {fieldnames}")

    def domain_of_row(row):
        d = norm_domain(row.get(col, "")) if col else ""
        if not d and email_col:
            e = norm_domain(row.get(email_col, ""))
            d = "" if e in FREEMAIL else e
        return d
    return rows, fieldnames, col or email_col, domain_of_row


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True, help="CSV (domain/website/url/email column) or .txt one domain per line")
    ap.add_argument("--domain-col", help="column holding the domain/website (auto-detected)")
    ap.add_argument("--out-dir", help="output folder (default: next to the input)")
    ap.add_argument("--target", action="append", default=[], help="target config JSON (repeatable)")
    ap.add_argument("--target-text", help="ad-hoc target description (no config file)")
    ap.add_argument("--icp-prompt", help="client rubric .md used verbatim")
    ap.add_argument("--client", help="client folder name; auto-resolves its highest-version rubric")
    ap.add_argument("--company-data-source", default=DEFAULT_SOURCE,
                    help='name of the source of the CSV company columns, quoted in the prompts '
                         '(default "company data provider")')
    ap.add_argument("--company-cols", help="comma list: ONLY these CSV columns count as company data "
                                           "(default: every non-person column)")
    ap.add_argument("--stages", default="scrape,profile,fit,export")
    ap.add_argument("--limit", type=int, default=0, help="only the first N unique domains (test runs)")
    ap.add_argument("--max-pages", type=int, default=4, help="pages per site incl. homepage")
    ap.add_argument("--fetcher", choices=["local", "worker"], default="local")
    ap.add_argument("--no-browser-fallback", dest="browser_fallback", action="store_false",
                    help="turn OFF the Cloudflare Browser Run retry for JS-only / blocked homepages "
                         "(on by default; it only fires on thin or blocked pages)")
    ap.add_argument("--http2", action="store_true")
    ap.add_argument("--scrape-concurrency", type=int, default=25)
    ap.add_argument("--workers", type=int, default=40, help="parallel LLM calls")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--refresh-scrape", action="store_true")
    ap.add_argument("--refresh-profile", action="store_true")
    ap.add_argument("--refresh-fit", action="store_true")
    args = ap.parse_args()
    args.max_pages = max(1, min(args.max_pages, 8))
    stages = {s.strip() for s in args.stages.split(",")}
    only_cols = [c.strip() for c in args.company_cols.split(",")] if args.company_cols else None

    import warnings
    warnings.filterwarnings("ignore")

    rows, fieldnames, col, domain_of_row = load_input(args)
    domains = []
    for r in rows:
        d = domain_of_row(r)
        if d and d not in domains:
            domains.append(d)
    if args.limit:
        domains = domains[: args.limit]
        keep = set(domains)
        rows = [r for r in rows if domain_of_row(r) in keep]
    # company data per domain: merge non-empty fields across that domain's rows
    cd_by_domain: dict[str, dict] = {}
    for r in rows:
        d = domain_of_row(r)
        if not d:
            continue
        cur = cd_by_domain.setdefault(d, {})
        for k, v in company_data(r, col, only_cols).items():
            cur.setdefault(k, v)
    no_domain = sum(1 for r in rows if not domain_of_row(r))
    log(f"input: {len(rows)} rows, {len(domains)} unique domains (column '{col}'), "
        f"{no_domain} rows without a domain; company data source: {args.company_data_source}")

    targets = [load_target(p, None) for p in args.target]
    if args.target_text:
        targets.append(load_target(None, args.target_text))
    rubric_path = Path(args.icp_prompt).resolve() if args.icp_prompt else (
        resolve_client_prompt(args.client) if args.client else None)
    extra_hints = sorted({h for t in targets for h in t.get("page_hints", [])})

    pages = {r["domain"]: r for r in read_jsonl(PAGES_DB)}
    profiles = {r["domain"]: r for r in read_jsonl(PROFILES_DB)}
    fits = {r["key"]: r for r in read_jsonl(FITS_DB)}

    if "scrape" in stages:
        asyncio.run(run_scrape(domains, args, extra_hints, pages))
    llm = None
    if stages & {"profile", "fit"}:
        llm = LLM(args.model, args.workers)
    if "profile" in stages:
        run_profiles(domains, pages, cd_by_domain, llm, args, profiles)
    if "fit" in stages and (targets or rubric_path):
        run_fits(domains, pages, profiles, cd_by_domain, llm, args, fits, targets, rubric_path)
    if "export" in stages:
        # keep only fits computed against the CURRENT profile of each domain
        cur_keys = {}
        for d in domains:
            if d in profiles:
                for t in targets:
                    cur_keys[sha("|".join([d, profiles[d]["key"], json.dumps(t, sort_keys=True),
                                           FIT_PROMPT_VERSION, args.model]))] = 1
                if rubric_path:
                    cur_keys[sha("|".join([d, profiles[d]["key"], sha(rubric_path.read_text()),
                                           args.model, "rubric-v3"]))] = 1
        current = {k: v for k, v in fits.items() if k in cur_keys}
        inp = Path(args.input)
        out_dir = Path(args.out_dir) if args.out_dir else inp.parent
        stem = inp.stem + (f"_first{args.limit}" if args.limit else "")
        export(rows, fieldnames, domain_of_row, pages, profiles, current, targets, rubric_path,
               args, out_dir, stem, llm)


if __name__ == "__main__":
    main()
