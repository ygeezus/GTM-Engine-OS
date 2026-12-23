#!/usr/bin/env python3
"""
Competitor Research — Exa-powered competitor profile builder.

Fetches structured information about a competitor product using Exa search
(company category + neural search). Outputs a JSON profile for use in
copy-variable-gen and other skills.

Usage:
  python3 competitor_research.py --domain example.com --name "Example Co"
  python3 competitor_research.py --domain example.com --name "Example Co" --output /path/to/dir
  python3 competitor_research.py --domain example.com --name "Example Co" --overwrite
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.request
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

EXA_KEY = os.environ.get("EXA_API_KEY_1") or os.environ.get("EXA_API_KEY_2", "")
EXA_URL = "https://api.exa.ai/search"


def exa_search(query: str, category: str | None = None, num_results: int = 5,
               include_domains: list[str] | None = None,
               summary_query: str | None = None) -> list[dict]:
    body: dict = {
        "query": query,
        "numResults": num_results,
        "type": "neural",
        "contents": {
            "text": {"maxCharacters": 3000},
        }
    }
    if category:
        body["category"] = category
    if include_domains:
        body["includeDomains"] = include_domains
    if summary_query:
        body["contents"]["summary"] = {"query": summary_query}

    data = json.dumps(body).encode()
    req = urllib.request.Request(
        EXA_URL,
        data=data,
        headers={
            "x-api-key": EXA_KEY,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode()).get("results", [])
    except Exception as e:
        print(f"  Exa error: {e}", file=sys.stderr)
        return []


def build_profile(name: str, domain: str, num_results: int) -> dict:
    slug = domain.split(".")[0].lower().replace("-", "_")
    print(f"Researching {name} ({domain})...")

    # Pass 1: company category search on their domain
    print("  Pass 1: Exa company profile...")
    company_results = exa_search(
        query=f"site:{domain}",
        category="company",
        num_results=3,
        summary_query=f"What does {name} do? Who are their target customers? What are their key features and pricing?",
    )
    time.sleep(0.5)

    # Pass 2: neural search for product/feature/competitor context
    print("  Pass 2: Exa neural product research...")
    product_results = exa_search(
        query=f"{name} AI tool features target customers use cases review pricing",
        num_results=num_results,
        summary_query=f"What are {name}'s key features, target customers, and pricing? What can users create with it?",
    )
    time.sleep(0.5)

    # Pass 3: direct domain search for homepage content
    print("  Pass 3: Exa homepage content...")
    homepage_results = exa_search(
        query=f"{name} product",
        num_results=3,
        include_domains=[domain],
        summary_query=f"What does {name} offer? Who is it for? What are the main use cases?",
    )

    # Aggregate text
    all_results = company_results + product_results + homepage_results
    all_text = "\n\n---\n\n".join(
        f"SOURCE: {r.get('url', '')}\nTITLE: {r.get('title', '')}\n"
        f"SUMMARY: {r.get('summary', '')}\n"
        f"TEXT: {(r.get('text') or '')[:1000]}"
        for r in all_results
        if r.get("summary") or r.get("text")
    )

    # Extract best summary from company results first, then product results
    best_summary = ""
    for r in (company_results + product_results + homepage_results):
        s = r.get("summary", "").strip()
        if len(s) > len(best_summary):
            best_summary = s

    profile = {
        "name": name,
        "domain": domain,
        "slug": slug,
        "description": best_summary,
        "what_they_do": best_summary,
        "raw_results_count": len(all_results),
        "top_urls": [r.get("url", "") for r in all_results[:5]],
        "raw_text_for_prompts": all_text[:6000],
    }

    print(f"\n  Profile built. {len(all_results)} Exa results aggregated.")
    print(f"  Description preview: {best_summary[:200]}...")
    return profile


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--domain", required=True, help="Competitor domain, e.g. example.com")
    p.add_argument("--name", required=True, help="Competitor display name, e.g. 'Example Co'")
    p.add_argument("--output", default=".", help="Directory to save the JSON profile")
    p.add_argument("--num-results", type=int, default=5)
    p.add_argument("--overwrite", action="store_true")
    args = p.parse_args()

    if not EXA_KEY:
        print("ERROR: EXA_API_KEY_1 or EXA_API_KEY_2 not set in .env")
        sys.exit(1)

    slug = args.domain.split(".")[0].lower().replace("-", "_")
    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{slug}_research.json"

    if out_path.exists() and not args.overwrite:
        print(f"Profile already exists: {out_path}")
        print("Use --overwrite to re-fetch.")
        sys.exit(0)

    profile = build_profile(args.name, args.domain, args.num_results)

    with open(out_path, "w") as f:
        json.dump(profile, f, indent=2)

    print(f"\nSaved: {out_path}")
    print(f"\nNext: run copy-variable-gen with --competitor {out_path}")


if __name__ == "__main__":
    main()
