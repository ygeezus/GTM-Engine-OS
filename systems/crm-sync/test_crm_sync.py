import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from crm_sync import apply, plan, should_log_activity  # noqa: E402

OWNERS = {"1"}


def fields(record, incoming):
    return {c.field: c.new for c in plan({"id": "L1", **record}, incoming, OWNERS, "test")[0]}


def test_fills_gaps_but_keeps_what_people_wrote():
    assert fields({"title": "Head of Ops"}, {"title": "COO", "phone": "555"}) == {"phone": "555"}


def test_stage_only_moves_forward():
    assert fields({"stage": "new"}, {"stage": "attempting"}) == {"stage": "attempting"}
    assert fields({"stage": "connected"}, {"stage": "new"}) == {}


def test_people_decide_who_is_qualified():
    assert fields({"stage": "connected"}, {"stage": "disqualified"}) == {}
    assert fields({"stage": "qualified"}, {"stage": "connected"}) == {}


def test_inactive_owner_is_refused():
    assert fields({}, {"owner_id": "9"}) == {}
    assert fields({}, {"owner_id": "1"}) == {"owner_id": "1"}


def crm(ignore_writes=False):
    data = {"L1": {"phone": None}}
    write = (lambda i, v: None) if ignore_writes else (lambda i, v: data[i].update(v))
    return data, (lambda i: data[i]), write


def test_a_silent_failure_is_reported():
    changes, _ = plan({"id": "L1", "phone": None}, {"phone": "555"}, OWNERS, "test")
    _, read, write = crm(ignore_writes=True)
    assert "did not keep it" in apply(changes, read, write, lambda e: None)[0]


def test_does_not_overwrite_a_change_made_meanwhile():
    changes, _ = plan({"id": "L1", "phone": None}, {"phone": "555"}, OWNERS, "test")
    data, read, write = crm()
    data["L1"]["phone"] = "777"
    assert "someone else" in apply(changes, read, write, lambda e: None)[0]
    assert data["L1"]["phone"] == "777"


def test_activity_is_logged_once():
    seen = set()
    assert [should_log_activity(seen, "m1"), should_log_activity(seen, "m1")] == [True, False]
