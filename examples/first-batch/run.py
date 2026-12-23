#!/usr/bin/env python3
"""Ten accounts through the engine, offline: gates, suppression, timing, capacity, readiness, routing.

Every account that stops gets a reason. Nothing is sent.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "skills/buying-window/scripts"), str(ROOT / "skills/lead-routing/scripts")]
from route import Router  # noqa: E402
from score import rank  # noqa: E402

HERE = Path(__file__).parent


def gate(account: dict[str, Any]) -> str | None:
    """Return the reason an account stops, or None if it passes."""
    if account.get("suppressed"):
        return f"suppressed: {account['suppressed']}"
    failed = [g for g, ok in account["gates"].items() if ok is False]
    unknown = [g for g, ok in account["gates"].items() if ok is None]
    if failed:
        return f"fails fit gate: {', '.join(failed)}"
    if unknown:
        return f"needs review: {', '.join(unknown)} unknown"
    return None


def readiness(account: dict[str, Any]) -> str | None:
    contact = account.get("contact")
    if not contact:
        return "no contact found"
    if contact["email_status"] != "deliverable":
        return f"email is {contact['email_status']}"
    if not contact["employer_confirmed"]:
        return "current employer not confirmed"
    if not account.get("copy_approved"):
        return "copy not approved by a person"
    return None


def run(accounts: list[dict[str, Any]], today: date, capacity: int) -> dict[str, Any]:
    rows = {a["name"]: {"account": a["name"], "stage": "stopped", "reason": gate(a)} for a in accounts}
    passed = [a for a in accounts if rows[a["name"]]["reason"] is None]
    by_name = {a["name"]: a for a in passed}
    queue = []
    for r in rank(passed, today):
        row = rows[r["account"]]
        row.update(points=r["points"], why_now=r["why_now"])
        if r["status"] == "NO_WINDOW":
            row.update(stage="monitor", reason="good fit, no live signal")
        elif len(queue) >= capacity:
            row.update(stage="waiting", reason="over this week's capacity")
        else:
            queue.append(by_name[r["account"]])
    router = Router(json.loads((ROOT / "skills/lead-routing/fixtures/config.json").read_text()))
    for account in queue:
        row = rows[account["name"]]
        decision = router.route({"id": account["domain"], **account})
        hold = readiness(account)
        row.update(stage="held" if hold else "ready for approval to send", reason=hold or "all checks passed",
                   owner=decision["owner"], routing=decision["reason"])
    return {"total": len(accounts), "passed_fit": len(passed), "selected": len(queue),
            "ready": sum(r["stage"].startswith("ready") for r in rows.values()), "rows": list(rows.values())}


def report(result: dict[str, Any]) -> str:
    lines = ["# First batch report", "",
             f"**{result['total']} accounts -> {result['passed_fit']} passed fit -> {result['selected']} selected -> "
             f"{result['ready']} ready for approval.** Nothing was sent.", "",
             "| Account | Stage | Reason | Owner | Why now (internal) |", "|---|---|---|---|---|"]
    order = {"ready for approval to send": 0, "held": 1, "waiting": 2, "monitor": 3, "stopped": 4}
    for r in sorted(result["rows"], key=lambda r: (order[r["stage"]], -r.get("points", 0))):
        lines.append(f"| {r['account']} | {r['stage']} | {r['reason']} | {r.get('owner', '')} | {r.get('why_now', '')} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--accounts", type=Path, default=HERE / "accounts.json")
    parser.add_argument("--today", type=date.fromisoformat, default=date(2026, 1, 15))
    parser.add_argument("--capacity", type=int, default=5)
    args = parser.parse_args()
    print(report(run(json.loads(args.accounts.read_text()), args.today, args.capacity)))
