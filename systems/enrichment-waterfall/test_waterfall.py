import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from waterfall import Provider, Waterfall  # noqa: E402

DANA = {"name": "Dana", "domain": "northwind.example"}


def hit(email):
    return lambda person: {"email": email}


def miss(person):
    return None


def down(person):
    raise TimeoutError


def test_stops_at_the_first_valid_answer():
    w = Waterfall([Provider("a", 1, miss), Provider("b", 2, hit("dana@northwind.example")), Provider("c", 9, down)], 100)
    assert w.find(DANA) == {"status": "found", "email": "dana@northwind.example", "source": "b"}
    assert w.spent == 3


def test_an_email_from_another_company_is_rejected():
    w = Waterfall([Provider("a", 1, hit("dana@old.example")), Provider("b", 1, hit("dana@evilnorthwind.example"))], 10)
    assert w.find(DANA)["status"] == "not_found"
    assert w.stats["a"]["rejected"] == w.stats["b"]["rejected"] == 1


def test_an_outage_is_not_a_missing_person():
    assert Waterfall([Provider("a", 1, down), Provider("b", 1, miss)], 10).find(DANA)["status"] == "retry"


def test_budget_is_never_passed():
    w = Waterfall([Provider("a", 2, miss)], 5)
    assert [r["status"] for r in w.run([DANA] * 4)] == ["not_found", "not_found", "stopped", "stopped"]
    assert w.spent <= 5


def test_raw_answers_are_kept(tmp_path):
    log = tmp_path / "raw/log.jsonl"
    Waterfall([Provider("a", 1, hit("dana@northwind.example"))], 5, archive=log).find(DANA)
    assert json.loads(log.read_text())["raw"]["email"] == "dana@northwind.example"
