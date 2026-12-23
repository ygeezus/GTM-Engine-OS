#!/usr/bin/env python3
"""build_taxonomy — build the industry option set for jev-industry-classifier from the
official LinkedIn Industry Codes V2 page.

Source: https://learn.microsoft.com/en-us/linkedin/shared/references/reference-tables/industry-codes-v2
LinkedIn, Clay, Blitz and Apollo filters use this taxonomy, so a classified list can be
re-sourced with the same industry names.

Writes two files into ../taxonomy/:
  linkedin-industries-v2.json  every node (id, name, path, depth, description), 20 roots
  choice-options.json          the Jev Choice option set (sectors + industries)

Option rule (Jev Choice is reliable up to about 240 options, docs):
  - sectors  = the 20 root nodes
  - industries = every depth-2 node, plus the depth-3 children of the depth-2 nodes in
    EXPAND (the nodes where GTM targeting needs the finer split). The expanded depth-2
    node stays as an option for companies that fit no child.
  - Holding Companies has no children. It is an industry option under its own root.

Usage:
  build_taxonomy.py                 # download the page and rebuild both files
  build_taxonomy.py --html page.html  # rebuild from a saved copy of the page
"""
from __future__ import annotations

import argparse
import html as htmllib
import json
import re
import sys
from datetime import date
from pathlib import Path

URL = "https://learn.microsoft.com/en-us/linkedin/shared/references/reference-tables/industry-codes-v2"
OUT = Path(__file__).resolve().parents[1] / "taxonomy"
MAX_OPTIONS = 238  # docs: "a Choice works reliably up to roughly 240 options". 2 slots for other, cannot_tell.

EXPAND = (
    "Technology, Information and Internet", "Media and Telecommunications", "IT Services and IT Consulting",
    "Business Consulting and Services", "Advertising Services", "Design Services", "Research Services",
    "Legal Services", "Engineering Services", "Staffing and Recruiting", "Capital Markets",
    "Credit Intermediation", "Insurance", "Funds and Trusts", "Medical Practices", "Food and Beverage Manufacturing",
    "Food and Beverage Services", "Real Estate",
)


def fetch(url: str) -> str:
    import httpx

    r = httpx.get(url, follow_redirects=True, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    return r.text


def parse(page: str) -> list[dict]:
    rows = re.findall(r"<tr>\s*<td[^>]*>(\d+)</td>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>"
                      r"\s*</tr>", page, re.S)

    def clean(x: str) -> str:
        return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", "", x))).strip()

    nodes = []
    for i, n, h, d in rows:
        path = [p.strip() for p in clean(h).split(">") if p.strip()]
        nodes.append({"id": int(i), "name": clean(n), "path": path, "depth": len(path), "description": clean(d)})
    # The page also lists deprecated V1 roots after the 20 V2 roots. Keep only the V2 tree:
    # the first 20 depth-1 rows are the V2 roots.
    roots = [x["name"] for x in nodes if x["depth"] == 1][:20]
    return [x for x in nodes if x["path"][0] in roots]


def build_options(nodes: list[dict]) -> dict:
    roots = [x for x in nodes if x["depth"] == 1]
    sectors = {r["name"]: {"id": r["id"]} for r in roots}
    industries: dict[str, dict] = {}

    def add(x: dict) -> None:
        if x["name"] in industries:  # a name must be unique to be a Choice key
            raise SystemExit(f"duplicate industry name in option set: {x['name']}")
        industries[x["name"]] = {"id": x["id"], "sector": x["path"][0],
                                 "parent": x["path"][-2] if x["depth"] > 1 else "", "depth": x["depth"]}

    for x in nodes:
        if x["depth"] == 2 or (x["depth"] == 3 and x["path"][1] in EXPAND):
            add(x)
    for r in roots:  # a root with no children (Holding Companies) is its own industry
        if not any(x["depth"] == 2 and x["path"][0] == r["name"] for x in nodes):
            add(r)
    if len(industries) > MAX_OPTIONS:
        raise SystemExit(f"{len(industries)} industry options is above the {MAX_OPTIONS} limit. Trim EXPAND")
    # EXPAND matches the hierarchy label (path[1]). The node name can differ from it
    # ("Media & Telecommunications" vs "Media and Telecommunications").
    labels = {x["path"][1] for x in nodes if x["depth"] == 2}
    missing = [e for e in EXPAND if e not in labels]
    if missing:
        raise SystemExit(f"EXPAND names not found as depth-2 nodes: {missing}")
    return {"source": URL, "built": date.today().isoformat(), "expand": list(EXPAND),
            "sector_count": len(sectors), "industry_count": len(industries),
            "sectors": sectors, "industries": industries}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--html", type=Path, help="saved copy of the LinkedIn page (default: download it)")
    args = ap.parse_args()
    page = args.html.read_text(encoding="utf-8") if args.html else fetch(URL)
    nodes = parse(page)
    if len([x for x in nodes if x["depth"] == 1]) != 20:
        raise SystemExit("expected 20 V2 root industries. The page layout may have changed")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "linkedin-industries-v2.json").write_text(
        json.dumps({"source": URL, "fetched": date.today().isoformat(), "nodes": nodes}, indent=1,
                   ensure_ascii=False) + "\n", encoding="utf-8")
    opts = build_options(nodes)
    (OUT / "choice-options.json").write_text(json.dumps(opts, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    sys.stderr.write(f"nodes={len(nodes)} sectors={opts['sector_count']} industries={opts['industry_count']} "
                     f"-> {OUT}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
