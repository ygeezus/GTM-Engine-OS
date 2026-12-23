import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from audit import audit, parse_time  # noqa: E402

NOW = parse_time("2026-01-15T12:00:00Z")


def snapshot():
    return json.loads((ROOT / "fixtures/snapshot.json").read_text())


def test_each_silent_failure_is_found_once():
    found = {(f["check"], f["record"]) for f in audit(snapshot(), NOW)}
    assert found == {
        ("inactive_owner", "contact:11"),
        ("unowned_open_lead", "lead:21"),
        ("status_stage_conflict", "lead:22"),
        ("duplicate_email", "contact:12,13"),
        ("stale_sync", "sync"),
    }


def test_missing_sync_time_is_not_healthy():
    data = snapshot() | {"last_synced_activity_at": None}
    assert any(f["check"] == "stale_sync" for f in audit(data, NOW))


def test_clean_data_has_no_findings():
    data = {"owners": [{"id": "1"}], "contacts": [{"id": "1", "email": "a@b.example", "owner_id": "1", "status": "New"}],
            "leads": [{"id": "2", "contact_id": "1", "owner_id": "1", "stage": "new"}],
            "last_synced_activity_at": "2026-01-15T11:00:00Z"}
    assert audit(data, NOW) == []
