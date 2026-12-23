"""Dedupe the whole TAM at once, across every source, before any enrichment.

Keys (any hit merges, union-find): UEI, root domain, LinkedIn company URL, Google place ID,
normalized name + 5-digit zip (or name + city + state when there is no zip).
Inputs may use company_name|name, website|domain, linkedin_url|company_linkedin. Every input column is kept;
on conflict the first non-empty value wins, in the order the files are given (put the most trusted first).
Numeric award columns are summed across rows of one company. naics, source and naics_tier are joined.

--against <master.csv> marks each merged company in_existing=yes/no. That is the net-new check:
it shows what the new sources add over the list we already had.

Usage:
  python3 02_dedupe.py --in out/cad-data/src_gov_awards.csv [more.csv ...] --out out/cad-data/companies.csv \
      [--against clients/.../work/cad_companies_master.csv]
"""
from __future__ import annotations

import argparse
import logging
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from tam_lib import dedupe_keys, norm_name, read_csv, root_domain, write_csv  # noqa: E402

SUM = {"award_total", "dod_total"}
JOIN = {"source", "naics", "naics_desc", "naics_tier"}
log = logging.getLogger("dedupe")


class UF:
    def __init__(self) -> None:
        self.p: dict[int, int] = {}

    def find(self, x: int) -> int:
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[rb] = ra


def merge(rows: list[dict]) -> dict:
    out: dict = {}
    for r in rows:
        for k, v in r.items():
            if k in SUM or k in JOIN or v in (None, ""):
                continue
            out.setdefault(k, v)
    for k in SUM:
        vals = [float(r[k]) for r in rows if r.get(k) not in (None, "")]
        if vals:
            out[k] = round(sum(vals), 2)
    for k in JOIN:
        vals = list(dict.fromkeys(v for r in rows for v in str(r.get(k) or "").split(";") if v))
        if vals:
            out[k] = ";".join(sorted(vals) if k == "naics_tier" else vals)
    if out.get("award_total") and out.get("dod_total") not in (None, ""):
        out["dod_share"] = round(min(float(out["dod_total"]) / float(out["award_total"]), 1.0), 3)
    out["best_naics_tier"] = (out.get("naics_tier") or "").split(";")[0]
    out["source_rows"] = len(rows)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inputs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--against", default="", help="existing master CSV for the net-new check")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

    rows: list[dict] = []
    for p in a.inputs:
        rs = read_csv(p)
        for r in rs:
            r.setdefault("company_name", r.get("name", ""))
            r.setdefault("source", Path(p).stem)
        rows.extend(rs)
        log.info("%s: %d rows", p, len(rs))

    uf, owner = UF(), {}
    for i, r in enumerate(rows):
        uf.find(i)
        for k in dedupe_keys(r):
            if k in owner:
                uf.union(owner[k], i)
            else:
                owner[k] = i
    groups: dict[int, list[dict]] = defaultdict(list)
    for i, r in enumerate(rows):
        groups[uf.find(i)].append(r)
    merged = [merge(g) for g in groups.values()]

    if a.against:
        ex_dom, ex_nst = set(), set()
        for r in read_csv(a.against):
            d = root_domain(r.get("website") or r.get("domain") or r.get("company_domain"))
            if d:
                ex_dom.add(d)
            n = norm_name(r.get("company_name") or r.get("name"))
            if n:
                ex_nst.add(n)
        for m in merged:
            d = root_domain(m.get("domain") or m.get("website"))
            hit = (d and d in ex_dom) or norm_name(m.get("company_name")) in ex_nst
            m["in_existing"] = "yes" if hit else "no"
        new = sum(m["in_existing"] == "no" for m in merged)
        log.info("net-new vs %s: %d of %d (%.1f%%)", Path(a.against).name, new, len(merged), 100 * new / max(len(merged), 1))

    merged.sort(key=lambda m: -float(m.get("award_total") or 0))
    write_csv(a.out, merged)
    log.info("%d input rows -> %d companies -> %s", len(rows), len(merged), a.out)


if __name__ == "__main__":
    main()
