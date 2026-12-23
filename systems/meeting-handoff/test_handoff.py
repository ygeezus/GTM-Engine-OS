import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from handoff import handoff, stage_at  # noqa: E402

T = datetime.fromisoformat
CRM = {"dana@northwind.example": {"company": "Northwind", "replied_at": T("2026-01-10T09:00"), "owner": "ana",
                                  "stage_history": [(T("2026-01-10T09:00"), "attempting"), (T("2026-01-12T10:02"), "connected")]}}


def meet(**extra):
    return {"id": "m1", "guests": ["Dana@northwind.example"], "host": "ben", "booked_at": T("2026-01-12T10:00"), **extra}


def run(meeting, announced=None, reps=("ana", "ben")):
    return handoff(meeting, CRM, set() if announced is None else announced, set(reps), "queue")


def test_announced_once():
    done = set()
    assert run(meet(), done)["action"] == "announce"
    assert run(meet(), done)["action"] == "skip"


def test_uses_the_stage_when_it_was_booked():
    assert run(meet())["stage_when_booked"] == "attempting"
    assert stage_at([], T("2026-01-01")) is None


def test_a_copied_colleague_still_counts():
    assert run(meet(guests=["lee@northwind.example"]))["company"] == "Northwind"


def test_outbound_gets_credit_only_after_a_reply():
    assert run(meet())["source"] == "outbound"
    assert run(meet(booked_at=T("2026-01-09T10:00")))["source"] == "other"


def test_the_person_taking_the_call_is_told_and_nobody_is_not_an_answer():
    assert run(meet())["rep"] == "ben"
    assert run(meet(), reps=("ana",))["rep"] == "ana"
    assert run(meet(), reps=())["rep"] == "queue"


def test_strangers_go_to_a_person():
    assert run(meet(guests=["x@unknown.example"]))["action"] == "review"
