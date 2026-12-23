#!/usr/bin/env python3
"""Plan safe CRM changes, then apply them and read them back. Planning never writes."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

STAGES = ["new", "attempting", "connected"]           # automation may move forward through these
PERSON_ONLY = {"qualified", "disqualified"}           # only a person sets or changes these


@dataclass(frozen=True)
class Change:
    record: str
    field: str
    old: Any
    new: Any
    reason: str


def plan(record: dict[str, Any], incoming: dict[str, Any], active_owners: set[str], reason: str) -> tuple[list[Change], list[str]]:
    """Return the changes to make and a plain reason for everything skipped."""
    changes, skipped = [], []
    for field, new in incoming.items():
        old = record.get(field)
        if new in (None, "") or new == old:
            continue
        if field == "stage":
            if old in PERSON_ONLY or new in PERSON_ONLY:
                skipped.append(f"stage: only a person sets {new if new in PERSON_ONLY else old}")
            elif new not in STAGES:
                skipped.append(f"stage: unknown value {new}")
            elif old in STAGES and STAGES.index(new) < STAGES.index(old):
                skipped.append(f"stage: would move back from {old} to {new}")
            else:
                changes.append(Change(record["id"], field, old, new, reason))
        elif field == "owner_id" and new not in active_owners:
            skipped.append(f"owner_id: {new} is not an active user")
        elif old not in (None, ""):
            skipped.append(f"{field}: keeps the current value")
        else:
            changes.append(Change(record["id"], field, old, new, reason))
    return changes, skipped


def apply(changes: list[Change], read: Callable[[str], dict[str, Any]], write: Callable[[str, dict[str, Any]], None],
          log: Callable[[dict[str, Any]], None]) -> list[str]:
    """Write each change, then check the result. Returns problems."""
    problems = []
    for c in changes:
        if read(c.record).get(c.field) != c.old:
            problems.append(f"{c.record}.{c.field}: changed by someone else, left alone")
            continue
        write(c.record, {c.field: c.new})
        ok = read(c.record).get(c.field) == c.new
        log({**c.__dict__, "confirmed": ok})
        if not ok:
            problems.append(f"{c.record}.{c.field}: the CRM accepted it but did not keep it")
    return problems


def should_log_activity(seen: set[str], message_id: str) -> bool:
    """True once for each message, so a repeated webhook does not create a second activity."""
    if message_id in seen:
        return False
    seen.add(message_id)
    return True


if __name__ == "__main__":
    lead = {"id": "L1", "stage": "connected", "title": "Head of Ops", "phone": None, "owner_id": None}
    todo, left = plan(lead, {"stage": "attempting", "title": "COO", "phone": "555-0100", "owner_id": "9"}, {"1", "2"}, "reply received")
    for c in todo:
        print(f"change  {c.field}: {c.old} -> {c.new}  ({c.reason})")
    for line in left:
        print(f"skip    {line}")
