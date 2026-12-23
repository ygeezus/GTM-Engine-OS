import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from score import decay, rank  # noqa: E402

TODAY = date(2026, 1, 15)
ROWS = {r["account"]: r for r in rank(json.loads((ROOT / "fixtures/accounts.json").read_text()), TODAY)}


def test_two_categories_make_a_priority():
    assert ROWS["Northwind"]["status"] == "PRIORITY"


def test_one_observation_cannot_corroborate_itself():
    assert ROWS["Fabrikam"]["status"] == "ACTIVE"
    assert ROWS["Fabrikam"]["points"] == 30


def test_poor_fit_is_suppressed_but_keeps_its_score():
    assert ROWS["Contoso"]["status"] == "SUPPRESSED"
    assert ROWS["Contoso"]["points"] == 75


def test_expired_and_undated_signals():
    assert ROWS["Litware"]["status"] == "NO_WINDOW"
    assert ROWS["Tailspin"]["points"] == 15
    assert ROWS["Tailspin"]["undated"] == ["funding"]
    assert decay("2026-02-01", TODAY) == 0
