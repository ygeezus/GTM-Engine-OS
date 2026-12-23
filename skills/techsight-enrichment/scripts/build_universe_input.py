#!/usr/bin/env python3
"""
Diff every CSV in an inputs directory against existing techsight cache files
to produce two files:

  1. all_domains_universe_<date>.csv — every unique company_domain across the
     directory (handy reference, ungated)
  2. domains_to_scan_<date>.csv      — the subset that is NOT yet in any cache
     (the actual list to feed to techsight_enrich_resumable.py)

Usage:
  python3 build_universe_input.py \\
      --inputs-dir <dir> \\
      [--cache <path or glob>]* \\
      [--domain-col company_domain] \\
      [--output-domains all_domains.csv] \\
      [--output-missing domains_to_scan.csv]

If no --cache args are given, autodetects techsight_enriched_*.csv and
techsight_results_*.jsonl in --inputs-dir.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import date
from glob import glob
from pathlib import Path


def load_csv_domains(path: Path, col: str = "domain") -> set[str]:
    out: set[str] = set()
    if not path.exists():
        return out
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            d = (row.get(col) or "").strip().lower()
            if d:
                out.add(d)
    return out


def load_jsonl_domains(path: Path) -> set[str]:
    out: set[str] = set()
    if not path.exists():
        return out
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                d = rec["domain"].strip().lower()
                out.add(d)
            except (json.JSONDecodeError, KeyError):
                continue
    return out


def autodetect_caches(inputs_dir: Path) -> list[Path]:
    patterns = ["techsight_enriched_*.csv", "techsight_results_*.jsonl"]
    out: list[Path] = []
    for pat in patterns:
        out.extend(sorted(inputs_dir.glob(pat)))
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--inputs-dir", required=True)
    p.add_argument("--cache", action="append", default=[])
    p.add_argument("--domain-col", default="company_domain")
    p.add_argument("--output-domains", default=None,
                   help="Output: union of unique domains. Default: all_domains_universe_<date>.csv")
    p.add_argument("--output-missing", default=None,
                   help="Output: domains not yet in cache. Default: domains_to_scan_<date>.csv")
    args = p.parse_args()

    inputs_dir = Path(args.inputs_dir).resolve()
    if not inputs_dir.is_dir():
        sys.stderr.write(f"ERROR: --inputs-dir {inputs_dir} is not a directory\n")
        return 2

    today = date.today().strftime("%Y%m%d")
    out_all = Path(args.output_domains) if args.output_domains else (
        inputs_dir / f"all_domains_universe_{today}.csv"
    )
    out_missing = Path(args.output_missing) if args.output_missing else (
        inputs_dir / f"domains_to_scan_{today}.csv"
    )

    # 1. Universe of company_domain across every segment CSV (skip techsight outputs / backups)
    print(f"=== Scanning segment CSVs in {inputs_dir} ===")
    skip_substrs = ("techsight_", "all_domains_", "domains_to_scan_", ".backup", "_techstack")
    universe: set[str] = set()
    seen_files = 0
    for f in sorted(inputs_dir.glob("*.csv")):
        if any(s in f.name for s in skip_substrs):
            continue
        domains = load_csv_domains(f, col=args.domain_col)
        if domains:
            universe.update(domains)
            seen_files += 1
            print(f"  {f.name:<60} +{len(domains)} domains")
    print(f"  → {seen_files} segment files, {len(universe)} unique domains\n")

    if not universe:
        sys.stderr.write(f"ERROR: no domains found in any {args.domain_col} column under {inputs_dir}\n")
        return 1

    # 2. Cache lookup
    cache_paths: list[Path]
    if args.cache:
        cache_paths = []
        for spec in args.cache:
            spec_path = Path(spec)
            if not spec_path.is_absolute():
                spec_path = inputs_dir / spec
            matched = [Path(p) for p in sorted(glob(str(spec_path)))]
            if not matched and spec_path.exists():
                matched = [spec_path]
            cache_paths.extend(matched)
    else:
        cache_paths = autodetect_caches(inputs_dir)

    cached: set[str] = set()
    print(f"=== Reading {len(cache_paths)} cache files ===")
    for p in cache_paths:
        if p.suffix == ".csv":
            data = load_csv_domains(p, col="domain")
        elif p.suffix == ".jsonl":
            data = load_jsonl_domains(p)
        else:
            print(f"  SKIP unknown format: {p}")
            continue
        cached.update(data)
        print(f"  {p.name:<60} {len(data):>6} entries")
    print(f"  → {len(cached)} unique cached domains\n")

    missing = sorted(universe - cached)
    print(f"Universe:        {len(universe)}")
    print(f"Already cached:  {len(cached & universe)}")
    print(f"New to scan:     {len(missing)}\n")

    # 3. Write outputs
    with open(out_all, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["domain"])
        for d in sorted(universe):
            w.writerow([d])
    print(f"  → {out_all}")

    with open(out_missing, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["domain"])
        for d in missing:
            w.writerow([d])
    print(f"  → {out_missing}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
