"""People-search trick: titles and tools that only exist where the market's work happens -> the companies.

Source: QuickEnrich people search through treg. Notes:
5 CAD titles, US company HQ -> 18,367 people, rows carry company_url, address, zip, employee_count, LinkedIn.
Titles and tools come from markets/<market>.json -> people_search. We do not contact these people; they point at
the companies. Raw people rows are kept in full (JSONL). Companies are grouped by root domain.

Output: <out>.people.jsonl (every field), <out> companies CSV with
  source, company_name, domain, company_linkedin, address, city, state, zip, country, staff, industry, revenue,
  people_hits, sample_titles

Usage:
  python3 09_people_to_companies.py --market cad-data --out out/cad-data/src_people_titles.csv [--terms titles|tools|all]
      [--country US] [--max-pages 200]
"""
from __future__ import annotations

import argparse
import json
import logging
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from tam_lib import SKILL, root_domain, write_csv  # noqa: E402

log = logging.getLogger("people_to_companies")


def call(body: dict) -> dict:
    """One QuickEnrich page through treg. Max cost 0: a call that would charge is refused, never billed."""
    for attempt in range(4):
        p = subprocess.run(["treg", "call", "quickenrich.people.search", "--method", "POST",
                            "--header", "X-Treg-Route-Max-Cost: 0", "--data", json.dumps(body)],
                           capture_output=True, text=True, timeout=180)
        try:
            return json.loads(p.stdout)
        except json.JSONDecodeError:
            log.warning("bad page (attempt %d): %s", attempt + 1, (p.stderr or p.stdout)[:160])
    return {}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--market", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--terms", default="titles", choices=["titles", "tools", "all"])
    ap.add_argument("--country", default="US")
    ap.add_argument("--max-pages", type=int, default=200)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    ps = json.loads((SKILL / "markets" / f"{a.market}.json").read_text())["people_search"]
    terms = (ps["titles_any"] if a.terms in ("titles", "all") else []) + (ps["tools_any"] if a.terms in ("tools", "all") else [])
    out = Path(a.out)
    raw_path = out.with_suffix(".people.jsonl")
    body = {"title": {"include": terms[:100], "exclude": []}, "country_code": {"include": [a.country], "exclude": []},
            "per_page": 100, "page": 1}
    companies: dict[str, dict] = {}
    titles: dict[str, list] = defaultdict(list)
    n_people = 0
    with raw_path.open("w", encoding="utf-8") as raw:
        for page in range(1, a.max_pages + 1):
            d = call(body)
            rows = d.get("data") or []
            meta = d.get("meta") or {}
            for p in rows:
                raw.write(json.dumps(p, ensure_ascii=False) + "\n")
                n_people += 1
                dom = root_domain(p.get("company_url") or p.get("email_domain"))
                if not dom:
                    continue
                titles[dom].append(p.get("title") or "")
                if dom not in companies:
                    companies[dom] = {"source": f"quickenrich_{a.terms}", "company_name": p.get("company_name") or "",
                                      "domain": dom, "company_linkedin": p.get("company_linked") or "",
                                      "address": " ".join(x for x in [p.get("address1"), p.get("address2")] if x),
                                      "city": p.get("city") or p.get("locality") or "", "state": p.get("region_code") or "",
                                      "zip": p.get("zip") or "", "country": p.get("country_code") or a.country,
                                      "staff": p.get("employee_count") or "", "industry": p.get("industry") or "",
                                      "revenue": p.get("revenue") or ""}
            if page == 1:
                log.info("query total %s people across %s pages", meta.get("total"), meta.get("last_page"))
            if not meta.get("has_more") or not rows:
                break
            if page < 100:
                body["page"] = page + 1
            else:  # past 10,000 rows QuickEnrich pages by cursor only
                body.pop("page", None)
                body["cursor"] = meta.get("next_cursor")
                if not body["cursor"]:
                    break
            if page % 20 == 0:
                raw.flush()
                log.info("page %d: %d people, %d companies", page, n_people, len(companies))
                write_csv(out, [{**c, "people_hits": len(titles[d]), "sample_titles": "; ".join(list(dict.fromkeys(titles[d]))[:5])}
                                for d, c in companies.items()])  # checkpoint
    for dom, c in companies.items():
        c["people_hits"] = len(titles[dom])
        c["sample_titles"] = "; ".join(list(dict.fromkeys(titles[dom]))[:5])
    rows = sorted(companies.values(), key=lambda c: -c["people_hits"])
    write_csv(out, rows)
    log.info("%d people -> %d companies -> %s (raw people: %s)", n_people, len(rows), out, raw_path)


if __name__ == "__main__":
    main()
