import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples/first-batch"))
from run import run  # noqa: E402

ACCOUNTS = json.loads((ROOT / "examples/first-batch/accounts.json").read_text())
RESULT = run(ACCOUNTS, date(2026, 1, 15), 5)
ROWS = {r["account"]: r for r in RESULT["rows"]}


def test_every_account_ends_with_a_reason():
    assert len(ROWS) == 10 and all(r["reason"] for r in ROWS.values())


def test_unknown_fit_goes_to_review_even_with_a_strong_signal():
    assert ROWS["Tailspin Dental"]["reason"] == "needs review: size unknown"


def test_poor_fit_and_open_deals_stop_first():
    assert ROWS["Litware Labs"]["stage"] == ROWS["Proseware Oral"]["stage"] == "stopped"


def test_nothing_is_ready_without_verified_contact_and_approved_copy():
    ready = [r["account"] for r in ROWS.values() if r["stage"].startswith("ready")]
    assert ready == ["Northwind Dental", "Wingtip Dental"]
    assert ROWS["Fabrikam Smiles"]["reason"] == "copy not approved by a person"
    assert ROWS["Adatum Group"]["reason"] == "current employer not confirmed"


def test_capacity_limits_the_queue():
    assert run(ACCOUNTS, date(2026, 1, 15), 2)["selected"] == 2
