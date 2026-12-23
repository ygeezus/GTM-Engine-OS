#!/usr/bin/env python3
"""When a meeting is booked, decide who should know, whether outreach earned it, and announce it once."""
from __future__ import annotations

from datetime import datetime
from typing import Any


def stage_at(history: list[tuple[datetime, str]], when: datetime) -> str | None:
    """The stage when the meeting was booked, not now. Other automation may have moved it since."""
    past = [(t, s) for t, s in history if t <= when]
    return max(past)[1] if past else None


def handoff(meeting: dict[str, Any], people: dict[str, dict[str, Any]], announced: set[str],
            active_reps: set[str], fallback: str) -> dict[str, Any]:
    """`people` maps email to a CRM record: company, replied_at, stage_history, owner, thread."""
    if meeting["id"] in announced:
        return {"action": "skip", "reason": "already announced"}
    guests = [g.lower() for g in meeting["guests"]]
    match = next((people[g] for g in guests if g in people), None)
    if match is None:
        # A colleague may book after being copied in.
        domains = {g.split("@")[1] for g in guests}
        match = next((p for e, p in people.items() if e.split("@")[1] in domains and p.get("replied_at")), None)
    if match is None:
        return {"action": "review", "reason": "no matching person or company"}

    replied = match.get("replied_at")
    rep = next((r for r in (meeting.get("host"), match.get("owner")) if r in active_reps), fallback)
    announced.add(meeting["id"])
    return {"action": "announce", "rep": rep, "company": match["company"],
            "source": "outbound" if replied and replied <= meeting["booked_at"] else "other",
            "stage_when_booked": stage_at(match.get("stage_history", []), meeting["booked_at"]),
            "context": match.get("thread", "")}


if __name__ == "__main__":
    t = datetime.fromisoformat
    crm = {"dana@northwind.example": {"company": "Northwind", "replied_at": t("2026-01-10T09:00"), "owner": "ana", "thread": "Asked about routing across two regions",
                                      "stage_history": [(t("2026-01-10T09:00"), "attempting"), (t("2026-01-12T10:02"), "connected")]}}
    booked = {"id": "m1", "guests": ["lee@northwind.example"], "host": "ben", "booked_at": t("2026-01-12T10:00")}
    done: set[str] = set()
    print(handoff(booked, crm, done, {"ana", "ben"}, "queue"))
    print(handoff(booked, crm, done, {"ana", "ben"}, "queue"))
