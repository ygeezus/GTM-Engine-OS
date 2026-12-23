#!/usr/bin/env python3
"""
Resumable techsight enricher.

Scans a list of domains using techsight's async collector + detector,
writing each result to a JSONL checkpoint file as it completes.
Re-running picks up where it left off (skips domains already in JSONL).

Usage:
    python techsight_enrich_resumable.py \
        --input domains_to_scan_new_20260507.csv \
        --checkpoint techsight_results.jsonl \
        --output techsight_enriched_new_20260507.csv \
        --workers 100

Why this exists: stock `techsight enrich` chunks domains and waits for each
chunk's slowest tail before advancing, then writes the full CSV at the end.
On 10K+ domain runs that's both painfully slow and unrecoverable. This
streams every result to disk via asyncio.as_completed so one slow domain
doesn't block the rest, and a kill mid-run loses nothing.
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import json
import sys
import time
from pathlib import Path

import httpx
from http.cookiejar import CookieJar, DefaultCookiePolicy  # 2026-12-10: deny-all jar (shared jar slowed workers ~7x)

from techsight.collector import _collect_async
from techsight.detector import detect, Evidence
from techsight.output import detections_to_csv_value


def load_input_domains(path: Path, domain_col: str) -> list[str]:
    domains: list[str] = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            d = (row.get(domain_col) or "").strip().lower()
            if d:
                domains.append(d)
    return domains


def load_checkpoint(path: Path) -> dict[str, str]:
    """Returns dict[domain] = tech_stack_csv_value."""
    if not path.exists():
        return {}
    out: dict[str, str] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                out[rec["domain"]] = rec.get("tech_stack", "")
            except (json.JSONDecodeError, KeyError):
                continue
    return out


async def scan_one(
    domain: str,
    client: httpx.AsyncClient,
    sem: asyncio.Semaphore,
    skip_dns: bool,
    skip_cert: bool,
    skip_crt: bool,
    deep: bool,
    min_confidence: int,
) -> tuple[str, str]:
    async with sem:
        try:
            evidence = await _collect_async(domain, client, skip_dns, skip_cert, skip_crt, deep)
            detections = detect(evidence, min_confidence=min_confidence)
            tech_value = detections_to_csv_value(detections)
            return domain, tech_value
        except Exception as e:
            return domain, ""


async def run_async(
    domains: list[str],
    checkpoint_path: Path,
    workers: int,
    skip_dns: bool,
    skip_cert: bool,
    skip_crt: bool,
    deep: bool,
    min_confidence: int,
) -> dict[str, str]:
    sem = asyncio.Semaphore(workers)
    results: dict[str, str] = {}

    started_at = time.monotonic()
    last_log = started_at

    async with httpx.AsyncClient(cookies=CookieJar(policy=DefaultCookiePolicy(allowed_domains=[])), 
        verify=False,
        follow_redirects=True,
        headers={"User-Agent": "Mozilla/5.0 (compatible; TechSight/0.1)"},
        limits=httpx.Limits(max_connections=None, max_keepalive_connections=workers),
        timeout=httpx.Timeout(20.0, connect=10.0),
    ) as client:
        tasks = [
            asyncio.create_task(
                scan_one(d, client, sem, skip_dns, skip_cert, skip_crt, deep, min_confidence)
            )
            for d in domains
        ]

        with open(checkpoint_path, "a", encoding="utf-8") as ckpt:
            done = 0
            for fut in asyncio.as_completed(tasks):
                domain, tech = await fut
                results[domain] = tech
                ckpt.write(json.dumps({"domain": domain, "tech_stack": tech}) + "\n")
                ckpt.flush()
                done += 1

                now = time.monotonic()
                if done % 50 == 0 or now - last_log > 10:
                    elapsed = now - started_at
                    rate = done / elapsed if elapsed > 0 else 0
                    remaining = len(tasks) - done
                    eta_min = (remaining / rate / 60) if rate > 0 else float("inf")
                    print(
                        f"  [{done}/{len(tasks)}] {done*100/len(tasks):.1f}% — "
                        f"{rate*60:.0f} dom/min, ETA {eta_min:.1f} min",
                        flush=True,
                    )
                    last_log = now

    return results


def write_output_csv(
    input_path: Path,
    output_path: Path,
    domain_col: str,
    tech_col: str,
    results: dict[str, str],
) -> dict[str, int]:
    """Read input CSV, attach tech stack from results, write output."""
    rows: list[dict] = []
    with open(input_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = list(reader.fieldnames or [])
        if tech_col not in headers:
            headers.append(tech_col)
        for row in reader:
            d = (row.get(domain_col) or "").strip().lower()
            row[tech_col] = results.get(d, "")
            rows.append(row)

    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    enriched = sum(1 for r in rows if r.get(tech_col))
    empty = len(rows) - enriched
    return {"total": len(rows), "enriched": enriched, "empty": empty}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--checkpoint", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--domain-col", default="domain")
    p.add_argument("--tech-col", default="Tech Stack")
    p.add_argument("--workers", type=int, default=100)
    p.add_argument("--skip-dns", action="store_true")
    p.add_argument("--skip-cert", action="store_true")
    p.add_argument("--skip-crt", action="store_true", default=True,
                   help="Skip crt.sh fingerprinting (default: True; flaky and slow)")
    p.add_argument("--deep", action="store_true")
    p.add_argument("--min-confidence", type=int, default=95)
    args = p.parse_args()

    input_path = Path(args.input)
    checkpoint_path = Path(args.checkpoint)
    output_path = Path(args.output)

    print(f"Input: {input_path}")
    print(f"Checkpoint: {checkpoint_path}")
    print(f"Output: {output_path}")
    print(f"Workers: {args.workers}")
    print(f"Mode: skip_dns={args.skip_dns} skip_crt={args.skip_crt} skip_cert={args.skip_cert} deep={args.deep}")

    all_domains = load_input_domains(input_path, args.domain_col)
    print(f"Input domains: {len(all_domains)}")

    cached = load_checkpoint(checkpoint_path)
    print(f"Already in checkpoint: {len(cached)}")

    todo = [d for d in all_domains if d not in cached]
    print(f"To scan: {len(todo)}")

    if todo:
        new_results = asyncio.run(
            run_async(
                todo,
                checkpoint_path,
                workers=args.workers,
                skip_dns=args.skip_dns,
                skip_cert=args.skip_cert,
                skip_crt=args.skip_crt,
                deep=args.deep,
                min_confidence=args.min_confidence,
            )
        )
    else:
        new_results = {}

    # Final results = cached + new
    full = {**cached, **new_results}
    stats = write_output_csv(input_path, output_path, args.domain_col, args.tech_col, full)

    print(f"\nDone. Output: {output_path}")
    print(f"  Total: {stats['total']} | Enriched: {stats['enriched']} | Empty: {stats['empty']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
