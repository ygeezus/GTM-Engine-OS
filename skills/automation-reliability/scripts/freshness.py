#!/usr/bin/env python3
"""Flag jobs whose last finished success is too old. Start times are ignored on purpose."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


def parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def check(job: dict[str, Any], now: datetime) -> tuple[str, str]:
    finished = [parse_time(r["finished_at"]) for r in job["runs"]
                if r.get("status") == "success" and r.get("finished_at")]
    if not finished:
        return "ALERT", "no finished success on record"
    age = now - max(finished)
    limit = timedelta(minutes=job["max_age_minutes"])
    minutes = int(age.total_seconds() // 60)
    return ("ALERT" if age > limit else "OK"), f"last success {minutes} min ago, limit {job['max_age_minutes']}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=Path, required=True)
    parser.add_argument("--now", help="ISO time, for repeatable tests")
    args = parser.parse_args()
    now = parse_time(args.now) if args.now else datetime.now(timezone.utc)
    results = [(job["name"], job["owner"], *check(job, now)) for job in json.loads(args.jobs.read_text())]
    for name, owner, state, detail in results:
        print(f"{state:<7}{name:<20}{owner:<12}{detail}")
    return 1 if any(state == "ALERT" for _, _, state, _ in results) else 0


if __name__ == "__main__":
    sys.exit(main())
