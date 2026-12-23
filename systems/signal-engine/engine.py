#!/usr/bin/env python3
"""Turn raw signal events into one short, ranked list of accounts to act on."""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills/buying-window/scripts"))
from score import SIGNALS, rank  # noqa: E402


def clean_domain(value: str) -> str:
    return value.strip().lower().removeprefix("https://").removeprefix("http://").removeprefix("www.").split("/")[0]


def build_queue(events: list[dict[str, Any]], accounts: list[dict[str, Any]], today: date,
                limit: int = 10) -> dict[str, Any]:
    """Match events to known accounts, drop repeats, rank, and say what was left out."""
    known = {clean_domain(a["domain"]): {**a, "signals": []} for a in accounts}
    seen: set[tuple[str, str, str | None]] = set()
    dropped: dict[str, int] = {}

    def drop(reason: str) -> None:
        dropped[reason] = dropped.get(reason, 0) + 1

    for event in events:
        domain = clean_domain(event.get("domain", ""))
        if event.get("type") not in SIGNALS:
            drop("unknown signal type")
        elif not event.get("source"):
            drop("no source")
        elif domain not in known:
            drop("account not in our market")
        elif (domain, event["type"], event.get("date")) in seen:
            drop("repeat of the same event")
        else:
            seen.add((domain, event["type"], event.get("date")))
            known[domain]["signals"].append({"type": event["type"], "date": event.get("date")})

    queue, to_owner = [], []
    for row in rank(list(known.values()), today):
        account = next(a for a in known.values() if a["name"] == row["account"])
        if row["status"] not in ("PRIORITY", "ACTIVE") or row["points"] <= 0:
            continue
        # Customers and open deals already have someone. Tell that person instead.
        (to_owner if account.get("owner") else queue).append({**row, "owner": account.get("owner")})
    return {"queue": queue[:limit], "tell_owner": to_owner, "waiting": len(queue[limit:]), "dropped": dropped}


if __name__ == "__main__":
    data = json.loads((Path(__file__).parent / "sample.json").read_text())
    result = build_queue(data["events"], data["accounts"], date(2026, 1, 15))
    for title, rows in (("Reach out", result["queue"]), ("Tell the account owner", result["tell_owner"])):
        print(title)
        for r in rows:
            print(f"  {r['account']:<12}{r['status']:<10}{r['why_now']}" + (f"  [{r['owner']}]" if r["owner"] else ""))
    print(f"Left out: {result['dropped']}")
