"""Qualify by size, then score. Weights and gates live in markets/<market>.json -> score.

Signals (each scaled 0-1):
  archive_years   now - earliest of (founded on site, footer copyright, Wayback first capture), capped
  cad_tier        best NAICS tier A=1 / B=0.6 / C=0.3; company_type in non_producer_types forces 0
  size            best of: staff column if present, address count, open roles hint, award total (log)
  gov_award_total log10 scale, $10K -> 0, $100M -> 1
  hiring_cad      careers page names a market tool (SolidWorks, Revit ...) = 1, any open roles = 0.5

Gates: country (when known) and min_staff (only when a staff number exists; unknown size is kept, never dropped).
Risk: dod_share over the profile threshold -> risk_flag, no score change (see profile risk_flags.why).

Backtest (the acceptance check): --winners <csv with domain or company_name> = closed-won / positive replies.
It prints how many winners land in the top decile and their median percentile. If winners do not rank near
the top, the engine is not ready: change weights, not the winners list.

Usage:
  python3 05_score.py --in out/cad-data/companies_sites.csv --out out/cad-data/companies_scored.csv \
      --market cad-data [--winners winners.csv]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from tam_lib import SKILL, norm_name, read_csv, root_domain, write_csv  # noqa: E402

log = logging.getLogger("score")
STAFF_COLS = ("staff", "employee_count", "employees", "headcount", "company_size", "size")
TIER_VAL = {"A": 1.0, "B": 0.6, "C": 0.3}


def num(v) -> float | None:
    try:
        return float(str(v).replace(",", "").split("-")[0].strip().rstrip("+").lstrip("<>"))  # "5000 - 9999", ">10000"
    except (ValueError, AttributeError):
        return None


def score_row(r: dict, cfg: dict, prof: dict, year: int) -> dict:
    years = [int(y) for y in (num(r.get(k)) for k in ("founded_site", "copyright_min", "wayback_first_year", "founded", "registered_year"))
             if y and 1850 < y <= year]
    archive = (year - min(years)) if years else None
    cap = cfg.get("archive_years_cap", 30)
    staff = next((num(r.get(c)) for c in STAFF_COLS if num(r.get(c)) is not None), None)
    ctype = r.get("company_type") or ""
    type_tier = next((t for t, types in cfg.get("type_tier", {}).items() if ctype in types), "")
    tier = (r.get("best_naics_tier") or r.get("cad_tier") or type_tier).strip()[:1]
    amb = set(cfg.get("ambiguous_tools", []))
    tools = [t for t in (r.get("hiring_tools") or "").split(";") if t]
    strong = [t for t in tools if t not in amb]
    hiring = bool(strong) or len(set(tools)) >= 2  # an ambiguous word alone ("Vault") is not a CAD signal
    producer = ctype not in set(prof.get("non_producer_types", []))
    award = num(r.get("award_total")) or 0
    s = {
        "archive_years": min(archive, cap) / cap if archive is not None else 0.3,  # unknown age = neutral-low
        "cad_tier": TIER_VAL.get(tier, 0.4) if producer else 0.0,
        "size": max([0.0] + [x for x in [
            min(math.log10(staff) / math.log10(500), 1) if staff and staff > 1 else None,
            min((num(r.get("address_count")) or 0) / 5, 1),
            min((num(r.get("open_roles_hint")) or 0) / 10, 1),
            min(max(math.log10(award) - 5, 0) / 3, 1) if award > 0 else None] if x is not None]),
        "gov_award_total": min(max(math.log10(award) - 4, 0) / 4, 1) if award > 0 else 0.0,
        "hiring_cad": 1.0 if hiring else (0.5 if (num(r.get("open_roles_hint")) or 0) > 0 else 0.0),
    }
    w = cfg["weights"]
    total = sum(w[k] * s[k] for k in w) / sum(w.values()) * 100
    gates = cfg.get("gates", {})
    gate = "pass"
    country = (r.get("country") or "").upper()
    if gates.get("country") and country and country not in (gates["country"], "USA", "UNITED STATES"):
        gate = "fail_country"
    elif gates.get("min_staff") and staff is not None and staff < gates["min_staff"]:
        gate = "fail_staff"
    elif (gates.get("max_staff") and staff is not None and staff > gates["max_staff"]) or \
            (gates.get("max_award_total") and award > gates["max_award_total"]):
        gate = "fail_too_big"
    elif set(gates.get("exclude_business_types", [])) & set((r.get("business_types") or "").split(";")):
        gate = "fail_business_type"
    flags = []
    thr = cfg.get("risk_flags", {}).get("dod_share_over")
    if thr is not None and (num(r.get("dod_share")) or 0) > thr:
        flags.append("dod_heavy_check_data_rights")
    if set(gates.get("flag_business_types", [])) & set((r.get("business_types") or "").split(";")):
        flags.append("sam_other_than_small")  # SAM size flag from the award record; check staff before routing
    risk = ";".join(flags)
    return {"archive_years": archive if archive is not None else "", "staff_known": staff if staff is not None else "",
            **{f"s_{k}": round(v, 3) for k, v in s.items()}, "score": round(total, 1), "gate": gate, "risk_flag": risk}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--market", required=True)
    ap.add_argument("--winners", default="")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    prof = json.loads((SKILL / "markets" / f"{a.market}.json").read_text())
    cfg = prof["score"]
    year = dt.date.today().year
    rows = [{**r, **score_row(r, cfg, prof, year)} for r in read_csv(a.inp)]
    rows.sort(key=lambda r: (r["gate"] != "pass", -r["score"]))
    n = len(rows)
    for i, r in enumerate(rows):
        r["rank"] = i + 1
        r["percentile"] = round(100 * (1 - i / max(n, 1)), 1)
        r["priority"] = "P1" if r["percentile"] >= 90 else "P2" if r["percentile"] >= 60 else "P3"
    write_csv(a.out, rows)
    log.info("%d scored, %d pass gates, %d risk-flagged -> %s", n, sum(r["gate"] == "pass" for r in rows),
             sum(bool(r["risk_flag"]) for r in rows), a.out)

    if a.winners:
        wins = read_csv(a.winners)
        wd = {root_domain(w.get("domain") or w.get("website")) for w in wins} - {""}
        wn = {norm_name(w.get("company_name") or w.get("name")) for w in wins} - {""}
        hits = [r for r in rows if root_domain(r.get("domain")) in wd or norm_name(r.get("company_name")) in wn]
        if not hits:
            log.warning("backtest: none of %d winners are in this TAM -> source gap, not a scoring result", len(wins))
            return
        pct = [r["percentile"] for r in hits]
        top = sum(p >= 90 for p in pct)
        log.info("backtest: %d of %d winners found in TAM | top decile %d (%.0f%%) | median percentile %.1f",
                 len(hits), len(wins), top, 100 * top / len(hits), statistics.median(pct))


if __name__ == "__main__":
    main()
