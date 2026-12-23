#!/usr/bin/env python3
"""Read-only CRM outcome audit. Checks business results, not API responses."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

BASE = "https://api.hubapi.com"
OPEN_STAGES = {"new", "attempting", "connected"}


def parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def audit(snapshot: dict[str, Any], now: datetime, max_sync_age_hours: float = 24) -> list[dict[str, str]]:
    """Return one finding per broken outcome."""
    active = {str(o["id"]) for o in snapshot["owners"] if not o.get("archived")}
    contacts = {str(c["id"]): c for c in snapshot["contacts"]}
    findings: list[dict[str, str]] = []

    def add(check: str, record: str, detail: str) -> None:
        findings.append({"check": check, "record": record, "detail": detail})

    for kind, rows in (("contact", snapshot["contacts"]), ("lead", snapshot["leads"])):
        for row in rows:
            owner = str(row.get("owner_id") or "")
            if owner and owner not in active:
                add("inactive_owner", f"{kind}:{row['id']}", f"owner {owner} is archived or missing")

    for lead in snapshot["leads"]:
        stage = (lead.get("stage") or "").strip().lower()
        if stage in OPEN_STAGES and not lead.get("owner_id"):
            add("unowned_open_lead", f"lead:{lead['id']}", f"stage {stage} has no owner")
        contact = contacts.get(str(lead.get("contact_id") or ""))
        status = ((contact or {}).get("status") or "").strip().lower()
        if stage and status and stage != status:
            add("status_stage_conflict", f"lead:{lead['id']}", f"lead is {stage}, contact is {status}")

    by_email: dict[str, list[str]] = defaultdict(list)
    for contact in snapshot["contacts"]:
        email = (contact.get("email") or "").strip().lower()
        if email:
            by_email[email].append(str(contact["id"]))
    for ids in by_email.values():
        if len(ids) > 1:
            add("duplicate_email", "contact:" + ",".join(sorted(ids)), f"{len(ids)} contacts share one email")

    # No timestamp is a finding. Unknown must not pass as healthy.
    if "last_synced_activity_at" in snapshot:
        last = snapshot["last_synced_activity_at"]
        if not last:
            add("stale_sync", "sync", "no synced activity found")
        elif now - parse_time(last) > timedelta(hours=max_sync_age_hours):
            hours = (now - parse_time(last)).total_seconds() / 3600
            add("stale_sync", "sync", f"newest synced activity is {hours:.0f} hours old")
    return findings


def get(path: str, params: dict[str, str], token: str) -> dict[str, Any]:
    request = urllib.request.Request(f"{BASE}{path}?{urllib.parse.urlencode(params)}",
                                     headers={"Authorization": f"Bearer {token}"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if attempt == 4 or (error.code != 429 and error.code < 500):
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("unreachable")


def pages(path: str, params: dict[str, str], token: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    query = {"limit": "100", **params}
    while True:
        body = get(path, query, token)
        rows += body.get("results", [])
        after = body.get("paging", {}).get("next", {}).get("after")
        if not after:
            return rows
        query["after"] = after


def fetch_live(token: str) -> dict[str, Any]:
    owners = [{"id": o["id"], "archived": flag == "true"}
              for flag in ("false", "true")
              for o in pages("/crm/v3/owners", {"archived": flag}, token)]
    contacts = [{"id": c["id"], "email": c["properties"].get("email"),
                 "owner_id": c["properties"].get("hubspot_owner_id"),
                 "status": c["properties"].get("hs_lead_status")}
                for c in pages("/crm/v3/objects/contacts",
                               {"properties": "email,hubspot_owner_id,hs_lead_status"}, token)]
    labels = {s["id"]: s["label"]
              for p in get("/crm/v3/pipelines/leads", {}, token).get("results", []) for s in p["stages"]}
    leads = []
    for lead in pages("/crm/v3/objects/leads", {"properties": "hubspot_owner_id,hs_pipeline_stage",
                                                "associations": "contacts"}, token):
        linked = lead.get("associations", {}).get("contacts", {}).get("results", [])
        stage = lead["properties"].get("hs_pipeline_stage") or ""
        leads.append({"id": lead["id"], "owner_id": lead["properties"].get("hubspot_owner_id"),
                      "stage": labels.get(stage, stage), "contact_id": linked[0]["id"] if linked else None})
    # Sync age is left out: which activity proves your sync is alive is specific to your setup.
    return {"owners": owners, "contacts": contacts, "leads": leads}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--snapshot", type=Path)
    source.add_argument("--live", action="store_true")
    parser.add_argument("--save-snapshot", type=Path)
    parser.add_argument("--now", help="ISO time, for repeatable tests")
    parser.add_argument("--max-sync-age-hours", type=float, default=24)
    args = parser.parse_args()
    try:
        if args.live:
            token = os.environ.get("HUBSPOT_TOKEN")
            if not token:
                raise RuntimeError("HUBSPOT_TOKEN is not set")
            snapshot = fetch_live(token)
        else:
            snapshot = json.loads(args.snapshot.read_text())
        if args.save_snapshot:
            args.save_snapshot.parent.mkdir(parents=True, exist_ok=True)
            args.save_snapshot.write_text(json.dumps(snapshot, indent=2))
        now = parse_time(args.now) if args.now else datetime.now(timezone.utc)
        findings = audit(snapshot, now, args.max_sync_age_hours)
    except Exception as error:  # noqa: BLE001 - an audit that cannot run must be loud
        print(f"AUDIT COULD NOT RUN: {error}", file=sys.stderr)
        return 2
    for finding in findings:
        print(f"{finding['check']:<24}{finding['record']:<24}{finding['detail']}")
    print(f"\n{len(findings)} findings, {len(snapshot['contacts'])} contacts, {len(snapshot['leads'])} leads checked")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
