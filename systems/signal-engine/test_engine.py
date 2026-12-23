import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from engine import build_queue, clean_domain  # noqa: E402

DATA = json.loads((HERE / "sample.json").read_text())
OUT = build_queue(DATA["events"], DATA["accounts"], date(2026, 1, 15))


def test_strong_fit_with_two_kinds_of_evidence_comes_first():
    assert [r["account"] for r in OUT["queue"]] == ["Northwind", "Litware"]
    assert OUT["queue"][0]["status"] == "PRIORITY"


def test_a_signal_never_rescues_a_poor_fit():
    assert "Contoso" not in str(OUT["queue"])


def test_owned_accounts_go_to_their_owner():
    assert [(r["account"], r["owner"]) for r in OUT["tell_owner"]] == [("Fabrikam", "ana")]


def test_everything_left_out_has_a_reason():
    assert OUT["dropped"] == {"repeat of the same event": 1, "account not in our market": 1, "no source": 1}


def test_domains_match_however_they_are_written():
    assert clean_domain("https://WWW.Northwind.example/jobs?x=1") == "northwind.example"
