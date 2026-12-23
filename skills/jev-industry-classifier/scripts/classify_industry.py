#!/usr/bin/env python3
"""jev-industry-classifier — classify a raw list of company websites by industry
(LinkedIn Industry Codes V2), ecommerce yes/no, customer type and site status, at Jev
prices. Built for big lists with no firmographics (for example 180K bare domains).

Flow per domain:
  1. Scrape stage (code, async, homepage only). site_signals.fetch_site() extracts the
     title, meta description, nav, headings and text, and detects in code the platform
     (Shopify, WooCommerce, ...), JS framework, cart signals, parked and placeholder
     fingerprints, bot walls and DNS death. Free fallbacks with caps: the html-scraper
     Worker and Keenable fetch for thin, JS-rendered and blocked sites, Keenable search for
     unreachable and dead sites. Browser Run and Serper are paid and off unless a cap is set.
     Cached in database/website-profiles/homepages.jsonl.
  2. Status rules (code). parked and placeholder -> no model call. dead or unreachable
     with no search results -> no_evidence, no call.
  3. One request per domain (never batched): sector Choice (20 LinkedIn roots), industry
     Choice (230 LinkedIn industries), customer_type Choice, sells_online Noul, and
     parked_or_placeholder Noul when page text exists.
  4. compose() in code. The industry is reported only when its sector agrees with the
     sector Choice and both clear their thresholds. Else the sector alone, else unclear.
     Ecommerce combines the code platform signal with the Noul.
  5. Outputs: <output>.csv (input rows + ind_* columns, Clay-ready), <output>_summary.md
     (the shape of the list: status, sector, industry, ecommerce, B2B/B2C, failure rate,
     cost), <output>_shape.csv (pivot), <output>_review_sample.csv (stratified sample for
     hand labels, scored by score_gold.py).

Backends: --backend auto (Jev when TYPESAFE_API_KEY exists; else Clef when the run fits in the
free Workers AI allowance; else Bedrock on AWS credits), jev, clef, bedrock, workers-ai. Cloudflare
calls are capped by scripts/lib/cf_budget.py. --mock and --dry-run need no key.

Usage:
  classify_industry.py --input sites.csv --output out/ind.csv --mock --sample 20
  classify_industry.py --input sites.txt --output out/ind.csv --sample 25            # live test
  classify_industry.py --input sites.csv --output out/ind.csv --sample 1000            # pilot
  classify_industry.py --input sites.csv --output out/ind.csv --sample 0             # full list
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import json
import logging
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
REPO = SKILL.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "skills" / "jev-company-classifier" / "scripts"))

import jev_runner as jr  # noqa: E402
import site_signals as ss  # noqa: E402
import backends as wa  # noqa: E402

log = logging.getLogger("jev")
DEFAULT_CONFIG = SKILL / "config" / "industry-v1.json"
TAXONOMY = SKILL / "taxonomy" / "choice-options.json"
STORE = REPO / "database" / "website-profiles" / "homepages.jsonl"
ESCAPES = ("other", "cannot_tell")

OUTPUT_COLS = [
    "ind_verdict", "ind_status", "ind_parked_or_dead", "ind_final_domain", "ind_evidence",
    "ind_sector", "ind_industry", "ind_industry_level", "ind_industry_confidence", "ind_sector_confidence",
    "ind_industry_guess", "ind_sector_mismatch", "ind_linkedin_industry_id",
    "ind_ecommerce", "ind_p_ecommerce", "ind_ecommerce_signal", "ind_ecommerce_platform", "ind_site_platform",
    "ind_dynamic_site", "ind_js_framework", "ind_customer_type", "ind_customer_type_confidence",
    "ind_p_parked", "ind_title", "ind_meta_description", "ind_reason",
    "ind_backend", "ind_model", "ind_source", "ind_input_tokens", "ind_error", "ind_config", "ind_questions_hash",
    "ind_answers_json",
]


# ── config + questions ────────────────────────────────────────────────────────
def load_config(path: Path) -> tuple[dict, dict]:
    cfg = json.loads(path.read_text(encoding="utf-8"))
    tax = json.loads(TAXONOMY.read_text(encoding="utf-8"))
    rules = cfg["status_rules"]
    for st in ("live", "redirected", "thin", "js_rendered", "blocked", "unreachable", "dead", "parked", "placeholder"):
        if st not in rules:
            raise SystemExit(f"config status_rules has no rule for site status '{st}'")
    return cfg, tax


def fields_ref(present: set[str]) -> str:
    parts = []
    if "site_text" in present or "site_meta" in present:
        parts.append("`site`")
    if "search_results" in present:
        parts.append("`search_results`")
    if "company" in present:
        parts.append("`company`")
    return " and ".join(parts) or "`site`"


def _fill(obj, fields: str):
    if isinstance(obj, str):
        return obj.replace("{fields}", fields)
    if isinstance(obj, dict):
        return {k: _fill(v, fields) for k, v in obj.items()}
    return obj


def build_questions(cfg: dict, tax: dict, present: set[str]) -> dict:
    f = fields_ref(present)
    q = cfg["questions"]
    esc = cfg["escape_options"]
    qs: dict = {
        "sector": {"type": "choice", "instructions": _fill(q["sector"]["instructions"], f),
                   "criteria": {**{s: None for s in tax["sectors"]}, **esc}},
        # Option names are the LinkedIn names. A depth-3 option carries its parent so the
        # model sees the branch. Others are null (name is clear on its own), which keeps
        # the request near 2-3K tokens.
        "industry": {"type": "choice", "instructions": _fill(q["industry"]["instructions"], f),
                     "criteria": {**{n: (f"under {m['parent']}" if m["depth"] == 3 else None)
                                     for n, m in tax["industries"].items()}, **esc}},
        "customer_type": {"type": "choice", "instructions": _fill(q["customer_type"]["instructions"], f),
                          "criteria": q["customer_type"]["criteria"]},
        "sells_online": {"type": "noul", "instructions": _fill(q["sells_online"]["instructions"], f),
                         "criteria": q["sells_online"]["criteria"]},
    }
    if "site_text" in present:
        p = q["parked_or_placeholder"]
        qs["parked_or_placeholder"] = {"type": "noul", "instructions": p["instructions"], "criteria": p["criteria"]}
    return qs


def questions_hash(cfg: dict, tax: dict) -> str:
    return jr.stable_hash({"q": cfg["questions"], "esc": cfg["escape_options"], "v": cfg["version"],
                           "tax": tax["built"], "n": tax["industry_count"]})


# ── input ─────────────────────────────────────────────────────────────────────
def read_input(path: Path) -> tuple[list[dict], list[str]]:
    if path.suffix.lower() == ".txt":
        rows = [{"domain": ln.strip()} for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        return rows, ["domain"]
    return jr.read_csv(path)


# ── scrape stage ──────────────────────────────────────────────────────────────
def load_store(domains: set[str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if not STORE.exists():
        return out
    with STORE.open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("domain") in domains:
                out[rec["domain"]] = rec
    return out


async def scrape(domains: list[str], args) -> dict:
    import httpx

    caps = {"worker": args.max_worker, "keenable": args.max_keenable, "browser_run": args.max_browser_run,
            "serper": args.max_serper}
    budgets = {n: ss.Budget(n, 0 if args.no_fallback else caps[n]) for n in ss.BUDGET_NAMES}
    STORE.parent.mkdir(parents=True, exist_ok=True)
    sem = asyncio.Semaphore(args.scrape_concurrency)
    done = [0]
    t0 = time.time()
    limits = httpx.Limits(max_connections=args.scrape_concurrency * 2, max_keepalive_connections=50)
    timeout = httpx.Timeout(args.fetch_timeout, connect=min(10.0, args.fetch_timeout))
    headers = {"User-Agent": ss.UA, "Accept-Language": "en-US,en;q=0.9", "Accept": "text/html,application/xhtml+xml"}
    out: dict[str, dict] = {}
    with STORE.open("a", encoding="utf-8") as fh:
        async with httpx.AsyncClient(headers=headers, limits=limits, timeout=timeout) as client, \
                httpx.AsyncClient(timeout=90.0) as api:  # credentialed API calls never share the page client
            async def one(d: str) -> None:
                async with sem:
                    rec = await ss.fetch_site(client, d)
                    rec = await ss.apply_fallbacks(api, rec, budgets)
                rec["scraped_at"] = jr.now()
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                out[d] = rec
                done[0] += 1
                if done[0] % 250 == 0 or done[0] == len(domains):
                    fh.flush()
                    log.info("scraped %d/%d (%.1f/s)", done[0], len(domains), done[0] / max(time.time() - t0, 0.01))
            await asyncio.gather(*[one(d) for d in domains])
    for b in budgets.values():
        log.info("fallback %s: used %d of cap %d%s", b.name, b.used, b.cap, f" (disabled: {b.disabled})" if b.disabled else "")
    out["__budgets__"] = {b.name: {"used": b.used, "cap": b.cap, "disabled": b.disabled} for b in budgets.values()}
    return out


# ── state ─────────────────────────────────────────────────────────────────────
def site_text(rec: dict) -> tuple[str, str]:
    """(text, evidence) — fallback page text wins when the homepage was thin or blocked."""
    fb = rec.get("fallbacks") or {}
    alt = fb.get("page_text") or ""
    home = (rec.get("fields") or {}).get("text") or ""
    if alt and len(alt) > len(home):
        return alt, fb.get("page_text_source") or "fallback"
    return home, "worker" if fb.get("worker") else "homepage"


def build_state(u: jr.Unit, rec: dict, cfg: dict, text_cap: int, use_page: bool) -> tuple[dict, set[str], str]:
    th = cfg["thresholds"]
    f = rec.get("fields") or {}
    sig = rec.get("signals") or {}
    state: dict = {}
    present: set[str] = set()
    evidence = "none"
    if use_page:
        text, evidence = site_text(rec)
        site = {"domain": u.domain}
        if rec.get("final_domain") and rec["final_domain"] != u.domain:
            site["redirects_to"] = rec["final_domain"]
        for k, cap in (("title", 200), ("meta_description", 400), ("og_site_name", 120)):
            if f.get(k):
                site[k] = f[k][:cap]
        if f.get("nav"):
            site["nav"] = f["nav"][:30]
        if f.get("headings"):
            site["headings"] = f["headings"][:10]
        if sig.get("platforms"):
            site["platform_detected_by_code"] = sig["platforms"][:3]
        if sig.get("product_schema"):
            site["has_product_markup"] = True
        meta_chars = len(site.get("title", "")) + len(site.get("meta_description", ""))
        if len(text) >= th["min_text_chars"]:
            site["text"] = jr.truncate(text, text_cap)
            present.add("site_text")
        if meta_chars >= 40 or "text" in site:
            present.add("site_meta")
            state["site"] = site
        else:
            evidence = "none"
    serp = (rec.get("fallbacks") or {}).get("serp") or []
    # Search results count only when one of them is from this domain. Without that, a
    # dead or odd domain picks up results about other companies (a made-up domain got
    # "Technology"). A defunct company with old indexed pages still counts.
    if not any(x.get("same_site") or x.get("kg") for x in serp):
        serp = []
    if serp and "site_text" not in present:
        res = [{k: v for k, v in s.items() if k in ("title", "snippet", "type") and v} for s in serp]
        if sum(len(json.dumps(r)) for r in res) >= th["min_serp_chars"]:
            state["search_results"] = res
            state.setdefault("site", {"domain": u.domain})
            present.add("search_results")
            evidence = "serp" if evidence == "none" else evidence + "+serp"
    name = u.get(jr.NAME_COLS)
    if name and state:
        state["company"] = {"name": name}
        present.add("company")
    return state, present, evidence


# ── composition (code only) ───────────────────────────────────────────────────
def _noul(a: dict, qid: str) -> float | None:
    v = (a.get(qid) or {}).get("noul")
    return float(v) if isinstance(v, (int, float)) else None


def _choice(a: dict, qid: str) -> tuple[str, float]:
    x = a.get(qid) or {}
    return str(x.get("choice") or ""), float(x.get("confidence") or 0.0)


def compose(answers: dict, cfg: dict, tax: dict, rec: dict) -> dict:
    th = cfg["thresholds"]
    sig = rec.get("signals") or {}
    out: dict = {}
    p_park = _noul(answers, "parked_or_placeholder")
    out["ind_p_parked"] = round(p_park, 4) if p_park is not None else ""
    if p_park is not None and p_park >= th["parked_hit"]:
        return {**out, "ind_verdict": "parked", "ind_industry_level": "none", "ind_ecommerce": "n/a",
                "ind_reason": f"model says the page is parked or a placeholder (p={p_park:.2f})"}

    sec, sec_c = _choice(answers, "sector")
    ind, ind_c = _choice(answers, "industry")
    meta = tax["industries"].get(ind) or {}
    out.update({"ind_sector_confidence": round(sec_c, 4), "ind_industry_confidence": round(ind_c, 4),
                "ind_industry_guess": ind})
    agree = bool(meta) and meta["sector"] == sec
    out["ind_sector_mismatch"] = bool(meta) and sec not in ESCAPES and not agree
    if meta and agree and ind_c >= th["industry_confidence"] and sec_c >= th["sector_confidence"]:
        out.update({"ind_sector": sec, "ind_industry": ind, "ind_industry_level": "industry",
                    "ind_linkedin_industry_id": meta["id"]})
        why = f"industry '{ind}' ({ind_c:.2f}) agrees with sector ({sec_c:.2f})"
    elif (meta and out["ind_sector_mismatch"] and cfg.get("on_sector_mismatch") == "industry"
          and ind_c >= th["industry_confidence"]):
        # LinkedIn root names are not intuitive (staffing sits under Administrative and
        # Support Services, non-profits under Consumer Services). A specific, confident
        # industry beats the coarse sector pick. The mismatch flag stays for review.
        out.update({"ind_sector": meta["sector"], "ind_industry": ind, "ind_industry_level": "industry",
                    "ind_linkedin_industry_id": meta["id"]})
        why = (f"industry '{ind}' ({ind_c:.2f}) overrides sector pick '{sec}' ({sec_c:.2f}). "
               f"Sector taken from the taxonomy")
    elif sec not in ESCAPES and sec and sec_c >= th["sector_confidence"]:
        out.update({"ind_sector": sec, "ind_industry": "", "ind_industry_level": "sector",
                    "ind_linkedin_industry_id": tax["sectors"][sec]["id"]})
        why = (f"sector '{sec}' ({sec_c:.2f}) only. Industry guess '{ind}' ({ind_c:.2f}) "
               + ("is under another sector" if out["ind_sector_mismatch"] else "is below the threshold or an escape"))
    elif meta and ind_c >= th["industry_confidence"] and sec in ESCAPES:
        out.update({"ind_sector": meta["sector"], "ind_industry": ind, "ind_industry_level": "industry",
                    "ind_linkedin_industry_id": meta["id"]})
        why = f"industry '{ind}' ({ind_c:.2f}). Sector Choice was '{sec}', sector taken from the taxonomy"
    else:
        out.update({"ind_sector": "", "ind_industry": "", "ind_industry_level": "unclear"})
        why = f"no confident answer (sector '{sec}' {sec_c:.2f}, industry '{ind}' {ind_c:.2f})"

    p_shop = _noul(answers, "sells_online")
    code = sig.get("ecommerce_signal", "none")
    out["ind_p_ecommerce"] = round(p_shop, 4) if p_shop is not None else ""
    if p_shop is None:
        ecom = "review"
    elif p_shop >= th["hit"] or (code == "strong" and p_shop > th["no"]):
        ecom = "yes"
    elif p_shop <= th["no"] and code != "strong":
        ecom = "no"
    else:
        ecom = "review"  # includes a commerce platform the model says is not a store
    out["ind_ecommerce"] = ecom

    ct, ct_c = _choice(answers, "customer_type")
    out["ind_customer_type"] = ct if ct_c >= th["customer_type_confidence"] else "unclear"
    out["ind_customer_type_confidence"] = round(ct_c, 4)
    out["ind_verdict"] = "classified" if out["ind_industry_level"] != "unclear" else "unclear"
    out["ind_reason"] = f"{why}. Ecommerce {ecom} (code signal {code}, p={out['ind_p_ecommerce']})"
    return out


def site_cols(rec: dict, status: str, evidence: str) -> dict:
    f = rec.get("fields") or {}
    sig = rec.get("signals") or {}
    plats = sig.get("platforms") or []
    fws = sig.get("frameworks") or []
    return {"ind_status": status, "ind_parked_or_dead": "yes" if status in ("parked", "placeholder", "dead") else "no",
            "ind_final_domain": rec.get("final_domain", ""), "ind_evidence": evidence,
            "ind_ecommerce_signal": sig.get("ecommerce_signal", ""),
            "ind_ecommerce_platform": ",".join(p for p in plats if p in ss.COMMERCE_PLATFORMS),
            "ind_site_platform": ",".join(plats), "ind_js_framework": ",".join(fws),
            "ind_dynamic_site": "yes" if status == "js_rendered" or (fws and (f.get("text_chars", 0) < ss.THIN_TEXT
                                                                              or "page_text" in (rec.get("fallbacks") or {})))
            else "no",
            "ind_title": (f.get("title") or "")[:200], "ind_meta_description": (f.get("meta_description") or "")[:300]}


# ── reports ───────────────────────────────────────────────────────────────────
def pct(n: int, d: int) -> str:
    return f"{100 * n / d:.1f}%" if d else "0%"


def write_reports(out_path: Path, per: list[dict], args, budgets: dict, usage_line: str, backend: str) -> None:
    n = len(per)
    st = Counter(r["ind_status"] for r in per)
    verdict = Counter(r["ind_verdict"] for r in per)
    ev = Counter(r["ind_evidence"] for r in per)
    cls = [r for r in per if r["ind_verdict"] == "classified"]
    sec = Counter(r["ind_sector"] for r in cls)
    ind = Counter(r["ind_industry"] for r in cls if r["ind_industry"])
    lvl = Counter(r["ind_industry_level"] for r in per)
    ecom_by_sec: dict[str, Counter] = defaultdict(Counter)
    ct_by_sec: dict[str, Counter] = defaultdict(Counter)
    for r in cls:
        ecom_by_sec[r["ind_sector"]][r["ind_ecommerce"]] += 1
        ct_by_sec[r["ind_sector"]][r["ind_customer_type"]] += 1
    unusable = st["parked"] + st["placeholder"] + st["dead"]
    no_ev = verdict["no_evidence"]
    failed = verdict["failed"]
    L = [f"# Industry shape — {out_path.stem}", "",
         f"Run {jr.now()} · backend `{backend}` · {n} unique domains · config `{args.config.name}`", "",
         "## Failure rate (the pilot gate)", "",
         "| Measure | Count | Share |", "|---|---|---|",
         f"| Parked, placeholder or dead (List Hygiene #3 removes these) | {unusable} | {pct(unusable, n)} |",
         f"| No evidence (unreadable and no search results) | {no_ev} | {pct(no_ev, n)} |",
         f"| Model call failed (re-run retries these) | {failed} | {pct(failed, n)} |",
         f"| Unclear (model not confident) | {verdict['unclear']} | {pct(verdict['unclear'], n)} |",
         f"| Classified | {len(cls)} | {pct(len(cls), n)} |", "",
         "## Site status", "", "| Status | Count | Share |", "|---|---|---|"]
    L += [f"| {k} | {v} | {pct(v, n)} |" for k, v in st.most_common()]
    L += ["", "## Evidence used", "", "| Evidence | Count |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in ev.most_common()]
    L += ["", "Fallback use: " + ", ".join(f"{k} {v['used']}/{v['cap']}" + (f" ({v['disabled']})" if v["disabled"] else "")
                                           for k, v in budgets.items()) if budgets else "Fallback use: scrape stage skipped"]
    L += ["", f"Level: {dict(lvl)}", "", "## Sectors (classified rows)", "",
          "| Sector | Count | Share | Ecommerce yes | B2B | B2C |", "|---|---|---|---|---|---|"]
    for s, v in sec.most_common():
        L.append(f"| {s} | {v} | {pct(v, len(cls))} | {ecom_by_sec[s]['yes']} | {ct_by_sec[s]['businesses']} "
                 f"| {ct_by_sec[s]['consumers']} |")
    L += ["", "## Top 40 industries", "", "| Industry | Count | Share |", "|---|---|---|"]
    L += [f"| {k} | {v} | {pct(v, len(cls))} |" for k, v in ind.most_common(40)]
    ecom = Counter(r["ind_ecommerce"] for r in cls)
    L += ["", f"Ecommerce (classified rows): {dict(ecom)}",
          f"Dynamic (JS-rendered) sites: {sum(1 for r in per if r['ind_dynamic_site'] == 'yes')}",
          f"Commerce platforms: {dict(Counter(p for r in per for p in r['ind_ecommerce_platform'].split(',') if p).most_common(10))}",
          "", "## Cost", "", usage_line, "",
          "## Before you trust these numbers", "",
          "- Thresholds are PLACEHOLDER. Hand-label `_review_sample.csv` and run `score_gold.py`.",
          "- Thresholds are per backend. Clef confidence runs low on the 232-option industry Choice. Bedrock confidence is self-reported.",
          "- A vertical is a target only when the sample accuracy for that sector is acceptable."]
    out_path.with_name(out_path.stem + "_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    pivot = Counter((r["ind_sector"], r["ind_industry"], r["ind_ecommerce"], r["ind_customer_type"]) for r in cls)
    with out_path.with_name(out_path.stem + "_shape.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["sector", "industry", "ecommerce", "customer_type", "companies"])
        for k, v in sorted(pivot.items(), key=lambda kv: -kv[1]):
            w.writerow([*k, v])

    # Stratified review sample: the external check. 4 per top-15 industry, the 15 least
    # confident classified rows, 5 per non-live status, 8 ecommerce yes, 8 no, 8 review.
    rnd = random.Random(7)
    picks: dict[str, dict] = {}

    def take(rows: list[dict], k: int, why: str) -> None:
        rows = [r for r in rows if r["_key"] not in picks]
        for r in rnd.sample(rows, min(k, len(rows))):
            picks[r["_key"]] = {**r, "sample_reason": why}

    for i, _ in ind.most_common(15):
        take([r for r in cls if r["ind_industry"] == i], 4, f"top industry: {i}")
    low = sorted(cls, key=lambda r: float(r["ind_industry_confidence"] or 0))[:15]
    take(low, 15, "lowest confidence")
    for s in ("parked", "placeholder", "dead", "blocked", "js_rendered", "redirected"):
        take([r for r in per if r["ind_status"] == s], 5, f"status: {s}")
    for e in ("yes", "no", "review"):
        take([r for r in cls if r["ind_ecommerce"] == e], 8, f"ecommerce: {e}")
    take([r for r in per if r["ind_verdict"] == "unclear"], 8, "unclear")
    cols = ["domain", "sample_reason", "ind_status", "ind_final_domain", "ind_evidence", "ind_sector", "ind_industry",
            "ind_industry_level", "ind_industry_confidence", "ind_ecommerce", "ind_customer_type", "ind_title",
            "ind_meta_description", "gold_status", "gold_sector", "gold_industry", "gold_ecommerce", "gold_notes"]
    with out_path.with_name(out_path.stem + "_review_sample.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in picks.values():
            w.writerow({**r, "domain": r["_key"][4:] if r["_key"].startswith("dom:") else r["_key"]})


# ── main ──────────────────────────────────────────────────────────────────────
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    jr.add_common_args(ap)
    ap.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    ap.add_argument("--scrape-concurrency", type=int, default=60)
    ap.add_argument("--fetch-timeout", type=float, default=15.0)
    ap.add_argument("--refresh-scrape", action="store_true", help="re-fetch domains already in the store")
    ap.add_argument("--skip-scrape", action="store_true", help="classify from the store only. Unscraped = no_evidence")
    ap.add_argument("--max-worker", type=int, default=20000,
                    help="cap: free html-scraper Worker fetches per run (Worker limit 100K/day). Default 20000")
    ap.add_argument("--max-keenable", type=int, default=5000,
                    help="cap: Keenable fetch + search requests per run (free 100K/month, shared). Default 5000")
    ap.add_argument("--max-browser-run", type=int, default=0,
                    help="PAID Cloudflare Browser Run renders per run. Default 0 = off (Cloudflare free tier only)")
    ap.add_argument("--max-serper", type=int, default=0,
                    help="PAID Serper searches per run. Default 0 = off (Keenable is the search default)")
    ap.add_argument("--no-fallback", action="store_true", help="no fallback lanes at all")
    ap.set_defaults(text_cap=2500, backend="auto")  # Jev; else Clef inside the free Cloudflare cap; else Bedrock
    args = ap.parse_args()
    jr.setup_logging(args.verbose)
    _load_env_keys(("CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN", "SERPER_API_KEY", "KEENABLE_API_KEY",
                    "CLOUDFLARE_WORKER_URL", "CLOUDFLARE_WORKER_KEY"))

    cfg, tax = load_config(args.config)
    qhash = questions_hash(cfg, tax)
    rows, fields = read_input(args.input)
    all_units = [u for u in jr.group_units(rows)]
    units = all_units[: args.sample] if args.sample else all_units
    no_domain = [u for u in units if not u.domain]
    domains = [u.domain for u in units if u.domain]
    log.info("config=%s@%s companies=%d of %d (rows %d), without a domain=%d",
             cfg["name"], cfg["version"], len(units), len(all_units), len(rows), len(no_domain))

    store = load_store(set(domains))
    budgets: dict = {}
    if not args.skip_scrape:
        todo = domains if args.refresh_scrape else [d for d in domains if d not in store]
        log.info("scrape: %d to fetch, %d cached in %s", len(todo), len(domains) - len(todo), STORE.name)
        if todo:
            got = asyncio.run(scrape(todo, args))
            budgets = got.pop("__budgets__", {})
            store.update(got)

    backend = "mock" if args.mock else args.backend  # set to the real backend after build_client()
    cfg = {**cfg, "thresholds": dict(cfg["thresholds"])}  # per-backend overrides are merged in below
    rules = cfg["status_rules"]
    ctx: dict[str, dict] = {}
    tag = f"{cfg['name']}@{cfg['version']}"

    def prepare(u: jr.Unit) -> jr.Prepared:
        rec = store.get(u.domain) or {}
        status = rec.get("site_status") or ("no_domain" if not u.domain else "not_scraped")
        action = rules.get(status, "serp_only")
        base = {"ind_config": tag, "ind_questions_hash": qhash, "ind_backend": backend}
        if action == "code_gate":
            ctx[u.key] = {**site_cols(rec, status, "homepage"), **base}
            hits = (rec.get("signals") or {}).get("park_hits") or (rec.get("signals") or {}).get("placeholder_hits") or []
            return jr.Prepared(code_result={**ctx[u.key], "jev_verdict": status, "ind_verdict": status,
                                            "ind_industry_level": "none", "ind_ecommerce": "n/a",
                                            "ind_reason": f"code gate: {status} ({', '.join(hits[:3]) or rec.get('final_domain', '')}). No model call"})
        state, present, evidence = build_state(u, rec, cfg, args.text_cap, use_page=action == "use_page")
        ctx[u.key] = {**site_cols(rec, status, evidence), **base}
        if not present - {"company"}:
            return jr.Prepared(code_result={**ctx[u.key], "jev_verdict": "no_evidence", "ind_verdict": "no_evidence",
                                            "ind_industry_level": "none", "ind_ecommerce": "n/a",
                                            "ind_reason": f"site status '{status}' and no usable text or search results. No model call"})
        qs = build_questions(cfg, tax, present)
        return jr.Prepared(state=state, questions=qs, required=list(qs))

    def compose_unit(u: jr.Unit, answers: dict) -> dict:
        res = compose(answers, cfg, tax, store.get(u.domain) or {})
        return {**ctx.get(u.key, {}), **res, "jev_verdict": res["ind_verdict"],
                "ind_answers_json": json.dumps(answers, separators=(",", ":"))}

    def fail_columns(u: jr.Unit, err: str) -> dict:
        return {**ctx.get(u.key, {}), "jev_verdict": "failed", "ind_verdict": "failed", "ind_error": err[:300]}

    client = None
    if not args.dry_run:
        client = jr.build_client(args, units, prepare)  # auto sizes the run to pick Jev, Clef or Bedrock
        backend = wa.backend_name(client)
        over = {k: v for k, v in (cfg.get("backend_thresholds") or {}).get(backend, {}).items()
                if not k.startswith("_")}
        if over:
            cfg["thresholds"].update(over)  # prepare() and compose_unit() read this same dict
            log.info("thresholds for backend %s: %s", backend, over)
    out_rows = jr.run(args, units=units, prepare=prepare, compose=compose_unit, questions_hash=qhash,
                      fail_columns=fail_columns, model_col="ind_model", total_units=len(all_units),
                      output_columns=OUTPUT_COLS, client=client)
    if out_rows is None:
        return 0
    for r in out_rows:  # runner bookkeeping keys -> ind_* columns
        r["ind_source"] = r.pop("jev_source", r.get("ind_source", ""))
        r["ind_input_tokens"] = r.pop("jev_input_tokens", r.get("ind_input_tokens", ""))
        r.pop("jev_verdict", None)
        r.pop("jev_status", None)
    cols = fields + [c for c in OUTPUT_COLS if c not in fields]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    jr.write_csv(args.output, cols, out_rows)
    first: dict[str, dict] = {}  # one row per company for the reports
    for x in out_rows:
        first.setdefault(jr.row_key(x), x)
    per_rows = [{**first[u.key], "_key": u.key} for u in units if u.key in first]
    usage = client.usage.summary() if client else ""
    write_reports(args.output, per_rows, args, budgets, usage, backend)
    log.info("verdicts: %s", dict(Counter(r["ind_verdict"] for r in per_rows)))
    log.info("wrote %d rows -> %s (+ _summary.md, _shape.csv, _review_sample.csv)", len(out_rows), args.output)
    return 1 if any(r["ind_verdict"] == "failed" for r in per_rows) else 0


def _load_env_keys(keys: tuple[str, ...]) -> None:
    import os

    env = REPO / ".env"
    if not env.exists():
        return
    for line in env.read_text(errors="ignore").splitlines():
        k, _, v = line.strip().partition("=")
        if k in keys and v and not os.environ.get(k):
            os.environ[k] = v.split(" #", 1)[0].strip().strip('"').strip("'")


if __name__ == "__main__":
    raise SystemExit(main())
