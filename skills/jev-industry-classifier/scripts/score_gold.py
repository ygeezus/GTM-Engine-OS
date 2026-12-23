#!/usr/bin/env python3
"""score_gold — score a classified CSV against hand labels, and sweep thresholds with
no new model calls (re-composes from ind_answers_json).

Gold CSV columns (either file shape works):
  - evals/known_domains.csv: domain, gold_sector, gold_ecommerce, gold_status
  - a filled <output>_review_sample.csv: domain, gold_status, gold_sector, gold_industry, gold_ecommerce
gold_sector and gold_industry accept alternatives separated by "|". Blank gold = not scored.

Usage:
  score_gold.py --pred out/ind.csv --gold evals/known_domains.csv
  score_gold.py --pred out/ind.csv --gold out/ind_review_sample.csv --sweep
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import classify_industry as ci  # noqa: E402


def read(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def dom(r: dict) -> str:
    return ci.ss.norm_domain(r.get("domain") or r.get("website") or r.get("company_domain") or "")


def alts(v: str) -> set[str]:
    return {x.strip() for x in (v or "").split("|") if x.strip()}


def score(pred: dict[str, dict], gold: list[dict]) -> tuple[dict, list[str]]:
    m = {k: [0, 0] for k in ("status", "sector", "industry", "ecommerce")}  # [right, scored]
    cover = [0, 0]
    misses: list[str] = []
    for g in gold:
        p = pred.get(dom(g))
        if not p:
            misses.append(f"{dom(g)}: not in predictions")
            continue
        if g.get("gold_status"):
            m["status"][1] += 1
            ok = p["ind_status"] == g["gold_status"] or (g["gold_status"] == "live" and p["ind_status"] in (
                "live", "redirected", "js_rendered", "thin", "blocked") and p["ind_verdict"] == "classified")
            m["status"][0] += ok
            if not ok:
                misses.append(f"{dom(g)}: status {p['ind_status']} vs gold {g['gold_status']}")
        gs = alts(g.get("gold_sector", ""))
        if gs:
            cover[1] += 1
            if p.get("ind_sector"):
                cover[0] += 1
                m["sector"][1] += 1
                ok = p["ind_sector"] in gs
                m["sector"][0] += ok
                if not ok:
                    misses.append(f"{dom(g)}: sector '{p['ind_sector']}' ({p.get('ind_industry') or '-'}) vs gold {sorted(gs)}")
            else:
                misses.append(f"{dom(g)}: no sector ({p['ind_verdict']}: {p.get('ind_reason', '')[:90]})")
        gi = alts(g.get("gold_industry", ""))
        if gi and p.get("ind_industry"):
            m["industry"][1] += 1
            m["industry"][0] += p["ind_industry"] in gi
        ge = (g.get("gold_ecommerce") or "").strip()
        if ge in ("yes", "no"):
            m["ecommerce"][1] += 1
            ok = p.get("ind_ecommerce") == ge
            m["ecommerce"][0] += ok
            if not ok:
                misses.append(f"{dom(g)}: ecommerce {p.get('ind_ecommerce')} (p={p.get('ind_p_ecommerce')}, "
                              f"code {p.get('ind_ecommerce_signal')}) vs gold {ge}")
    res = {k: (f"{r}/{n} = {100 * r / n:.0f}%" if n else "n/a") for k, (r, n) in m.items()}
    res["sector_coverage"] = f"{cover[0]}/{cover[1]}" if cover[1] else "n/a"
    return res, misses


def sweep(pred_rows: list[dict], gold: list[dict], cfg: dict, tax: dict) -> None:
    gmap = {dom(g): alts(g.get("gold_sector", "")) for g in gold if g.get("gold_sector")}
    print("\nsweep: industry_confidence x sector_confidence -> sector accuracy on decided rows, coverage")
    for ic in (0.0, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9):
        line = []
        for sc in (0.0, 0.1, 0.2, 0.3, 0.5, 0.7):
            th = {**cfg["thresholds"], "industry_confidence": ic, "sector_confidence": sc}
            c2 = {**cfg, "thresholds": th}
            right = decided = 0
            for r in pred_rows:
                d = dom(r)
                if d not in gmap or not r.get("ind_answers_json"):
                    continue
                out = ci.compose(json.loads(r["ind_answers_json"]), c2, tax, {})
                if out.get("ind_sector"):
                    decided += 1
                    right += out["ind_sector"] in gmap[d]
            n = len([1 for r in pred_rows if dom(r) in gmap and r.get("ind_answers_json")])
            line.append(f"s{sc}: {right}/{decided} cov {decided}/{n}")
        print(f"  i{ic}: " + " | ".join(line))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pred", type=Path, required=True)
    ap.add_argument("--gold", type=Path, required=True)
    ap.add_argument("--config", type=Path, default=ci.DEFAULT_CONFIG)
    ap.add_argument("--sweep", action="store_true")
    args = ap.parse_args()
    pred_rows = read(args.pred)
    pred: dict[str, dict] = {}
    for r in pred_rows:
        pred.setdefault(dom(r), r)
    gold = read(args.gold)
    res, misses = score(pred, gold)
    for k, v in res.items():
        print(f"{k:>16}: {v}")
    if misses:
        print("\nmisses:")
        for x in misses:
            print("  - " + x)
    if args.sweep:
        cfg, tax = ci.load_config(args.config)
        sweep(pred_rows, gold, cfg, tax)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
