"""Fill pattern-DB gaps from Prospeo's public per-company format pages (prospeo.io/c/<slug>-email-format).

This is the scrapable part of Prospeo's pattern data: plain HTTP, no key, no credits. Coverage is mostly larger
companies. Each page embeds JSON with
main_format, format_percent and the company website; a hit counts only when that website matches our domain.
Runs only on domains missing from tam/_shared/email_patterns.csv. Polite pacing (--rps, default 2). Cached.

Prospeo format words -> our tokens: {first}/{first name} -> {f}, {last}/{last name} -> {l},
{first initial} -> {fi}, {last initial} -> {li}.

Usage:
  python3 08_prospeo_formats.py --in out/<market>/companies_scored.csv [--limit 500] [--rps 2]
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).parent))
from tam_lib import PATTERN_DB, UA, JsonlCache, norm_name, read_csv, root_domain  # noqa: E402

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("pdb", Path(__file__).parent / "07_pattern_db.py")
pdb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pdb)

log = logging.getLogger("prospeo_formats")
TOKENS = [("{first initial}", "{fi}"), ("{last initial}", "{li}"), ("{first name}", "{f}"), ("{last name}", "{l}"),
          ("{first}", "{f}"), ("{last}", "{l}"), ("{f}", "{f}"), ("{l}", "{l}")]


def to_ours(fmt: str) -> str:
    out = fmt.strip().lower().split("@")[0]
    for a, b in TOKENS:
        out = out.replace(a, b)
    return out if re.fullmatch(r"(\{(f|l|fi|li)\}|[._-])+", out) else ""


def slugs(name: str) -> list[str]:
    n = norm_name(name)
    full = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")
    return list(dict.fromkeys(s for s in [re.sub(r"\s+", "-", n), full, n.split()[0] if n else ""] if s))[:3]


def fetch_format(client: httpx.Client, slug: str) -> dict | None:
    r = client.get(f"https://prospeo.io/c/{slug}-email-format", headers=UA, timeout=15)
    if r.status_code != 200:
        return None
    t = r.text.replace('\\"', '"')
    fm = re.search(r'"main_format":"([^"]+)"', t)
    pc = re.search(r'"main_format_percent":\s*"?([\d.]+)', t) or re.search(r'"format_percent":\s*"?([\d.]+)', t)
    site = re.search(r'"website":"([^"]+)"', t)
    if not fm:
        return None
    return {"format": fm.group(1), "percent": pc.group(1) if pc else "", "website": site.group(1) if site else ""}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--rps", type=float, default=2.0)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    db = pdb.load_db()
    cache = JsonlCache(PATTERN_DB.parent / "prospeo_formats.jsonl")
    todo = [r for r in read_csv(a.inp) if root_domain(r.get("domain")) and root_domain(r.get("domain")) not in db]
    if a.limit:
        todo = todo[:a.limit]
    hits = 0
    with httpx.Client(follow_redirects=True) as client:
        for r in todo:
            dom = root_domain(r["domain"])
            rec = cache.get(dom)
            if rec is None:
                rec = {"hit": False}
                for s in slugs(r.get("company_name") or ""):
                    time.sleep(1 / a.rps)
                    try:
                        got = fetch_format(client, s)
                    except httpx.HTTPError:
                        got = None
                    if got and root_domain(got["website"]) == dom and to_ours(got["format"]):
                        rec = {"hit": True, "slug": s, **got, "pattern": to_ours(got["format"])}
                        break
                cache.put(dom, rec)
            if rec.get("hit"):
                hits += 1
                db[dom] = {**db.get(dom, {}), "domain": dom, "pattern": db.get(dom, {}).get("pattern") or rec["pattern"],
                           "source": db.get(dom, {}).get("source") or "prospeo_page",
                           "prospeo_pattern": rec["pattern"], "prospeo_percent": rec.get("percent", "")}
    pdb.save_db(db)
    log.info("%d domains checked, %d Prospeo hits -> %s", len(todo), hits, PATTERN_DB)


if __name__ == "__main__":
    main()
