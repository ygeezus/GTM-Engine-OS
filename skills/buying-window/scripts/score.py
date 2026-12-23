#!/usr/bin/env python3
"""Rank accounts by fit and decayed timing signals. Standard library only."""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any

# Priors, not measurements. Replace with prevalence lift from your own closed-won data.
SIGNALS: dict[str, dict[str, Any]] = {
    "pricing_page_visit": {"points": 40, "category": "intent"},
    "usage_spike": {"points": 45, "category": "product"},
    "new_leader": {"points": 35, "category": "people"},
    "hiring_role": {"points": 30, "category": "hiring"},
    "hiring_surge": {"points": 20, "category": "hiring"},
    "funding": {"points": 30, "category": "funding"},
}
DECAY = ((30, 1.0), (60, 0.75), (90, 0.5), (180, 0.25))
STRONG = 25
GOOD_FIT = {"A", "B"}


def decay(signal_date: str | None, today: date) -> float:
    if not signal_date:
        return 0.5
    age = (today - date.fromisoformat(signal_date)).days
    if age < 0:
        return 0.0  # a future date is bad data, not a fresh signal
    return next((weight for limit, weight in DECAY if age <= limit), 0.0)


def score(account: dict[str, Any], today: date) -> dict[str, Any]:
    best: dict[str, tuple[float, str]] = {}
    undated = []
    for signal in account.get("signals", []):
        spec = SIGNALS.get(signal["type"])
        if spec is None:
            raise ValueError(f"unknown signal type: {signal['type']}")
        if not signal.get("date"):
            undated.append(signal["type"])
        points = spec["points"] * decay(signal.get("date"), today)
        # Keep one signal per category, so one observation cannot corroborate itself.
        if points > best.get(spec["category"], (0.0, ""))[0]:
            best[spec["category"]] = (points, signal["type"])
    fit = account.get("fit") in GOOD_FIT
    points = sum(p for p, _ in best.values())
    priority = fit and len(best) >= 2 and any(p >= STRONG for p, _ in best.values())
    status = "SUPPRESSED" if not fit else "PRIORITY" if priority else "ACTIVE" if points else "NO_WINDOW"
    why = ", ".join(f"{name} ({p:.0f})" for p, name in sorted(best.values(), reverse=True))
    return {"account": account["name"], "status": status, "points": round(points, 1), "why_now": why, "undated": undated}


def rank(accounts: list[dict[str, Any]], today: date) -> list[dict[str, Any]]:
    order = {"PRIORITY": 0, "ACTIVE": 1, "NO_WINDOW": 2, "SUPPRESSED": 3}
    return sorted((score(a, today) for a in accounts), key=lambda r: (order[r["status"]], -r["points"]))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--accounts", type=Path, required=True)
    parser.add_argument("--today", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()
    for r in rank(json.loads(args.accounts.read_text()), args.today):
        note = f"  [undated: {', '.join(r['undated'])}]" if r["undated"] else ""
        print(f"{r['status']:<12}{r['points']:>6}  {r['account']:<12}{r['why_now']}{note}")


if __name__ == "__main__":
    main()
