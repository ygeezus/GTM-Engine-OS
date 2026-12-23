#!/usr/bin/env python3
"""Stop bad campaigns before launch, and stop harmful ones after."""
from __future__ import annotations

import re
from typing import Any

TAG = re.compile(r"\{\{\s*(\w+)\s*\}\}")
EMPTY = {"", "none", "null", "nan", "undefined", "n/a", "unknown", "test"}
SHARED = {"info", "sales", "admin", "support", "hello", "contact", "team", "office"}


def render(template: str, lead: dict[str, Any]) -> tuple[str, list[str]]:
    problems = []

    def fill(match: re.Match[str]) -> str:
        value = str(lead.get(match[1]) if lead.get(match[1]) is not None else "").strip()
        if value.lower() in EMPTY:
            problems.append(f"{match[1]} is empty")
        return value

    text = TAG.sub(fill, template)
    if re.search(r"[{}]", text):
        problems.append("leftover braces")
    return text, problems


def preflight(campaign: dict[str, Any], leads: list[dict[str, Any]], suppressed: set[str],
              live_elsewhere: set[str], approved_senders: set[str]) -> list[str]:
    """Return every reason not to launch. An empty list means ready for a person to approve."""
    found = [f"sender not approved: {s}" for s in campaign["senders"] if s not in approved_senders]
    if not campaign["senders"]:
        found.append("no senders")
    if not leads:
        found.append("no leads")
    seen: set[str] = set()
    for lead in leads:
        email = lead["email"].strip().lower()
        local, _, domain = email.partition("@")
        checks = ((email in seen, "duplicate"), (email in suppressed or domain in suppressed, "suppressed"),
                  (email in live_elsewhere, "already in a live campaign"), (lead.get("email_status") != "deliverable", "email not verified"),
                  (local in SHARED, "shared inbox"))
        found += [f"{email}: {why}" for bad, why in checks if bad]
        seen.add(email)
        for i, step in enumerate(campaign["steps"], 1):
            found += [f"{email}: step {i}: {p}" for p in render(step, lead)[1]]
    return found


def should_pause(sent: int, bounced: int, complaints: int, max_bounce: float = 0.03, min_sent: int = 100,
                 early_bounces: int = 5) -> str | None:
    """Return the reason to pause, or None. A few early bounces count even before the rate means much."""
    if complaints:
        return "spam complaint"
    if sent < min_sent:
        return "several bounces early" if bounced >= early_bounces else None
    return "bounce rate is too high" if bounced / sent > max_bounce else None


if __name__ == "__main__":
    campaign = {"senders": ["sam@go-northwind.example"], "steps": ["Hi {{first_name}}, who owns routing at {{company}}?"]}
    leads = [{"email": "dana@fabrikam.example", "first_name": "Dana", "company": "Fabrikam", "email_status": "deliverable"},
             {"email": "info@contoso.example", "first_name": None, "company": "Contoso", "email_status": "catch_all"}]
    print("\n".join(preflight(campaign, leads, set(), set(), {"sam@go-northwind.example"})) or "ready for approval")
