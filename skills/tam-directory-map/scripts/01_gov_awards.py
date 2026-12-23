"""Source 1: federal contract winners by NAICS from USAspending.gov (free, no key).

Per NAICS code in the market profile:
  1. /api/v2/search/spending_by_category/recipient/  -> one row per recipient (name, UEI, total awarded)
  2. same call with awarding agency = Department of Defense -> DoD amount, for the dod_share risk flag
  3. /api/v2/recipient/{id}/  -> registered address, business types, transaction count (cached)

Output CSV (one row per recipient x NAICS, deduped later by 02_dedupe.py):
  source, company_name, uei, recipient_id, naics, naics_desc, naics_tier, award_total, dod_total, dod_share,
  award_count, address, city, state, zip, country, business_types

Usage:
  python3 01_gov_awards.py --market cad-data --out out/cad-data/src_gov_awards.csv [--max-per-naics 500] [--naics 541330,332710]
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).parent))
from tam_lib import SKILL, JsonlCache, write_csv  # noqa: E402

API = "https://api.usaspending.gov/api/v2"
DOD = [{"type": "awarding", "tier": "toptier", "name": "Department of Defense"}]
log = logging.getLogger("gov_awards")
_GAP_LOCK = threading.Lock()
_LAST = [0.0]
MIN_GAP = 0.35  # seconds between any two API calls (~3/s). 24 workers got this IP blocked.


def pace() -> None:
    with _GAP_LOCK:
        wait = _LAST[0] + MIN_GAP - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _LAST[0] = time.monotonic()


def post_retry(client: httpx.Client, url: str, body: dict, tries: int = 6) -> dict:
    """USAspending drops connections under load. Back off and retry before giving up."""
    for i in range(tries):
        try:
            pace()
            r = client.post(url, json=body)
            if r.status_code in (429, 500, 502, 503, 504):
                raise httpx.HTTPStatusError(str(r.status_code), request=r.request, response=r)
            r.raise_for_status()
            return r.json()
        except (httpx.TransportError, httpx.HTTPStatusError) as e:
            if i == tries - 1:
                raise
            log.warning("retry %d after %s", i + 1, type(e).__name__)
            time.sleep(min(5 * 2 ** i, 120))
    return {}


def recipients(client: httpx.Client, cfg: dict, naics: str, cap: int, agencies: list | None = None) -> list[dict]:
    out, page = [], 1
    while len(out) < cap:
        filters = {"award_type_codes": cfg["award_type_codes"], "naics_codes": {"require": [naics]},
                   "time_period": [{"start_date": cfg["start_date"], "end_date": cfg["end_date"]}]}
        if agencies:
            filters["agencies"] = agencies
        d = post_retry(client, f"{API}/search/spending_by_category/recipient/",
                       {"filters": filters, "limit": 100, "page": page})
        out.extend(d.get("results") or [])
        if not d.get("page_metadata", {}).get("hasNext"):
            break
        page += 1
    return out[:cap]


def detail(client: httpx.Client, cache: JsonlCache, rid: str) -> dict:
    hit = cache.get(rid)
    if hit is not None:
        return hit
    d = {}
    for i in range(4):
        try:
            pace()
            r = client.get(f"{API}/recipient/{rid}/")
            if r.status_code == 200:
                d = r.json()
                break
            if r.status_code not in (429, 500, 502, 503, 504):
                break
        except (httpx.HTTPError, json.JSONDecodeError):
            pass
        time.sleep(min(2 ** i, 10))
    if not d:
        return {"address": "", "city": "", "state": "", "zip": "", "country": "", "business_types": "", "award_count": ""}  # not cached: retried next run
    loc = d.get("location") or {}
    return cache.put(rid, {
        "address": " ".join(x for x in [loc.get("address_line1"), loc.get("address_line2")] if x),
        "city": loc.get("city_name") or "", "state": loc.get("state_code") or "",
        "zip": loc.get("zip") or "", "country": loc.get("country_code") or "",
        "business_types": ";".join(d.get("business_types") or []),
        "award_count": d.get("total_transactions") or "",
    })


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--market", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-per-naics", type=int, default=1000)
    ap.add_argument("--naics", default="", help="comma list to limit codes (default: all in the profile)")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

    prof = json.loads((SKILL / "markets" / f"{a.market}.json").read_text())
    cfg = prof["gov_awards"]
    only = {c.strip() for c in a.naics.split(",") if c.strip()}
    codes = [(tier, code, desc) for tier, m in cfg["naics"].items() for code, desc in m.items() if not only or code in only]
    out_path = Path(a.out)
    cache = JsonlCache(out_path.parent / "cache" / "usaspending_recipient.jsonl")

    rows = []
    with httpx.Client(timeout=60) as client:
        for tier, code, desc in codes:
            allr = recipients(client, cfg, code, a.max_per_naics)
            dod_list = recipients(client, cfg, code, a.max_per_naics * 2, DOD)
            dod = {x["recipient_id"]: x["amount"] for x in dod_list}
            dod_truncated = len(dod_list) >= a.max_per_naics * 2  # absent from a cut list = unknown, not zero
            with ThreadPoolExecutor(a.workers) as ex:
                dets = list(ex.map(lambda x: detail(client, cache, x["recipient_id"]), allr))
            for x, det in zip(allr, dets):
                total = float(x.get("amount") or 0)
                known = x["recipient_id"] in dod or not dod_truncated
                dt = float(dod.get(x["recipient_id"]) or 0)
                rows.append({"source": "usaspending", "company_name": x.get("name") or "", "uei": x.get("uei") or "",
                             "recipient_id": x["recipient_id"], "naics": code, "naics_desc": desc, "naics_tier": tier,
                             "award_total": round(total, 2), "dod_total": round(dt, 2) if known else "",
                             "dod_share": round(min(dt / total, 1.0), 3) if total > 0 and known else "",
                             **{k: v for k, v in det.items() if not k.startswith("_")}})
            log.info("naics %s (%s): %d recipients, %d with DoD awards", code, tier, len(allr), len(dod))
            write_csv(out_path, rows)  # checkpoint after each code
    write_csv(out_path, rows)
    log.info("wrote %d rows -> %s", len(rows), out_path)


if __name__ == "__main__":
    main()
