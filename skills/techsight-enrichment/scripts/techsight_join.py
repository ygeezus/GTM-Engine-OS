#!/usr/bin/env python3
"""
Build the master techsight enrichment cache from any number of CSV / JSONL
cache files, then join the `Tech Stack` column onto every segment CSV in an
inputs directory via `company_domain`.

Portable across clients — pass any outputs directory.

Usage:
    python3 techsight_join.py --inputs-dir clients/acme/lists

Optional:
    --cache <path>         # add a specific cache file (CSV with domain,Tech Stack
                           # or JSONL with {"domain","tech_stack"}). Repeatable.
    --segments seg1 seg2   # restrict to these segment prefixes (default: all *.csv)
    --master-out <path>    # explicit master output path (default: techsight_enriched_master_<date>.csv)
    --skip-existing-tech   # skip joining if target file already has non-empty Tech Stack
    --domain-col           # join key column on segment CSVs (default: company_domain)

Outputs (in --inputs-dir):
- techsight_enriched_master_<date>.csv
- <original_stem>_techstack.csv (one per source CSV joined)
- techstack_join_summary_<date>.json
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import date
from glob import glob
from pathlib import Path


def load_csv_cache(path: Path) -> dict[str, str]:
    cache: dict[str, str] = {}
    if not path.exists():
        return cache
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            d = (row.get("domain") or "").strip().lower()
            if d:
                cache[d] = (row.get("Tech Stack") or "").strip()
    return cache


def load_jsonl_cache(path: Path) -> dict[str, str]:
    cache: dict[str, str] = {}
    if not path.exists():
        return cache
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                d = rec["domain"].strip().lower()
                cache[d] = rec.get("tech_stack", "")
            except (json.JSONDecodeError, KeyError):
                continue
    return cache


def autodetect_caches(inputs_dir: Path) -> list[Path]:
    """Find every plausible techsight cache file under inputs_dir."""
    patterns = [
        "techsight_enriched_*.csv",
        "techsight_results_*.jsonl",
    ]
    out: list[Path] = []
    for pat in patterns:
        out.extend(sorted(inputs_dir.glob(pat)))
    # Drop master CSVs from the auto list — they're outputs, not inputs
    out = [p for p in out if "_master_" not in p.name]
    return out


def build_master(cache_paths: list[Path], out_path: Path) -> dict[str, str]:
    """Merge caches. Later cache wins on duplicate key (per file order)."""
    master: dict[str, str] = {}
    print("=== Merging techsight caches ===")
    for p in cache_paths:
        if not p.exists():
            print(f"  MISSING: {p}")
            continue
        if p.suffix == ".csv":
            data = load_csv_cache(p)
        elif p.suffix == ".jsonl":
            data = load_jsonl_cache(p)
        else:
            print(f"  SKIP unknown format: {p}")
            continue
        before = len(master)
        master.update(data)
        added = len(master) - before
        print(f"  {p.name:<60} {len(data):>6} entries (+{added} new)")
    print(f"  → Master combined: {len(master)} unique domains\n")

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["domain", "Tech Stack"])
        for d in sorted(master):
            w.writerow([d, master[d]])
    return master


def list_source_csvs(inputs_dir: Path, segments: list[str] | None) -> list[Path]:
    files: list[Path] = []
    if segments:
        for seg in segments:
            files.extend(sorted(inputs_dir.glob(f"{seg}*.csv")))
    else:
        files.extend(sorted(inputs_dir.glob("*.csv")))

    # Exclude techsight artifacts + backups + already-joined outputs
    skip = ("techsight_", "all_domains_", "domains_to_scan_", ".backup", "_techstack")
    return [f for f in files if not any(s in f.name for s in skip)]


def join_one(src: Path, master: dict[str, str], domain_col: str, skip_existing: bool) -> dict:
    out_path = src.with_name(src.stem + "_techstack.csv")
    rows_total = 0
    rows_with_tech = 0
    rows_empty_domain = 0

    with open(src, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        headers = list(reader.fieldnames or [])
        if domain_col not in headers:
            return {"file": src.name, "skipped": True, "reason": f"no {domain_col} column"}

        if "Tech Stack" not in headers:
            headers.append("Tech Stack")

        rows: list[dict] = []
        for row in reader:
            rows_total += 1
            d = (row.get(domain_col) or "").strip().lower()
            existing = (row.get("Tech Stack") or "").strip()
            if skip_existing and existing:
                # leave the existing value in place
                if existing:
                    rows_with_tech += 1
            elif not d:
                rows_empty_domain += 1
                row["Tech Stack"] = ""
            else:
                tech = master.get(d, "")
                row["Tech Stack"] = tech
                if tech:
                    rows_with_tech += 1
            rows.append(row)

    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=headers, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    rate = (rows_with_tech / rows_total * 100) if rows_total else 0
    return {
        "file": src.name,
        "out": out_path.name,
        "rows": rows_total,
        "with_tech": rows_with_tech,
        "empty_domain": rows_empty_domain,
        "tech_rate_pct": round(rate, 1),
    }


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--inputs-dir", required=True, help="Directory containing segment CSVs and techsight caches")
    p.add_argument("--cache", action="append", default=[], help="Explicit cache file (repeatable). Overrides autodetect.")
    p.add_argument("--segments", nargs="*", help="Optional segment prefixes to filter")
    p.add_argument("--master-out", default=None)
    p.add_argument("--skip-existing-tech", action="store_true",
                   help="When joining, leave existing non-empty Tech Stack values untouched")
    p.add_argument("--domain-col", default="company_domain")
    args = p.parse_args()

    inputs_dir = Path(args.inputs_dir).resolve()
    if not inputs_dir.is_dir():
        sys.stderr.write(f"ERROR: --inputs-dir {inputs_dir} is not a directory\n")
        return 2

    today = date.today().strftime("%Y%m%d")

    # 1. Pick caches
    cache_paths: list[Path]
    if args.cache:
        # Expand each --cache arg as a glob (allows --cache 'techsight_results_*.jsonl')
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
        if not cache_paths:
            sys.stderr.write(f"ERROR: no techsight cache files found in {inputs_dir}\n")
            return 2

    master_out = Path(args.master_out) if args.master_out else inputs_dir / f"techsight_enriched_master_{today}.csv"
    master = build_master(cache_paths, master_out)
    print(f"  → {master_out.name}\n")

    # 2. Join onto every segment CSV
    sources = list_source_csvs(inputs_dir, args.segments)
    print(f"=== Joining Tech Stack onto {len(sources)} segment CSVs ===")

    summary = []
    for src in sources:
        result = join_one(src, master, args.domain_col, args.skip_existing_tech)
        summary.append(result)
        if result.get("skipped"):
            print(f"  SKIP  {result['file']}  ({result['reason']})")
        else:
            print(f"  OK    {result['file']:<60} {result['rows']:>7} rows | "
                  f"tech: {result['with_tech']:>6} ({result['tech_rate_pct']:.1f}%)")

    # 3. Per-segment rollup (segment = prefix up to first underscore-separated tag)
    by_seg: dict[str, dict] = {}
    for r in summary:
        if r.get("skipped"):
            continue
        # use the first known segment prefix as the bucket
        prefix = r["file"].rsplit("_techstack.csv", 1)[0].split(".csv")[0]
        # take the leading uppercase chunk(s) as segment identifier
        parts = prefix.split("_")
        # heuristic: take up to 3 leading parts that are uppercase or known segment tokens
        seg_parts = []
        for piece in parts:
            if piece.isupper() or piece in {"healthtech", "insurtech", "legaltech", "contech", "proptech", "edtech"}:
                seg_parts.append(piece)
            else:
                break
        seg = "_".join(seg_parts) if seg_parts else parts[0]
        d = by_seg.setdefault(seg, {"files": 0, "rows": 0, "with_tech": 0})
        d["files"] += 1
        d["rows"] += r["rows"]
        d["with_tech"] += r["with_tech"]

    print("\n=== Per-segment aggregate ===")
    for seg, d in sorted(by_seg.items()):
        rate = (d["with_tech"] / d["rows"] * 100) if d["rows"] else 0
        print(f"  {seg:<35} {d['files']:>2} files | {d['rows']:>7} rows | "
              f"{d['with_tech']:>6} with tech ({rate:.1f}%)")

    summary_path = inputs_dir / f"techstack_join_summary_{today}.json"
    with open(summary_path, "w") as f:
        json.dump({
            "master_size": len(master),
            "master_csv": master_out.name,
            "files": summary,
            "by_segment": by_seg,
        }, f, indent=2)
    print(f"\nSummary: {summary_path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
