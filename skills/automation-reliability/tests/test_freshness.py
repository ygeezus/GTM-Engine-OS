import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from freshness import check, parse_time  # noqa: E402

NOW = parse_time("2026-01-15T12:00:00Z")
JOBS = {j["name"]: j for j in json.loads((ROOT / "fixtures/jobs.json").read_text())}


def test_recent_success_is_ok():
    assert check(JOBS["usage-to-crm"], NOW)[0] == "OK"


def test_fresh_queued_run_does_not_hide_a_dead_worker():
    assert check(JOBS["reply-alerts"], NOW)[0] == "ALERT"


def test_no_history_is_an_alert():
    assert check({"runs": [], "max_age_minutes": 5}, NOW)[0] == "ALERT"
