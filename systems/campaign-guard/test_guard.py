import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from guard import preflight, should_pause  # noqa: E402

CAMPAIGN = {"senders": ["s1"], "steps": ["Hi {{first_name}}, about {{company}}"]}


def lead(**extra):
    return {"email": "dana@fabrikam.example", "first_name": "Dana", "company": "Fabrikam", "email_status": "deliverable", **extra}


def run(leads, campaign=CAMPAIGN, suppressed=(), live=()):
    return preflight(campaign, leads, set(suppressed), set(live), {"s1"})


def test_a_clean_campaign_is_ready():
    assert run([lead()]) == []


def test_unapproved_senders_and_empty_campaigns_stop():
    assert "sender not approved: s2" in run([lead()], {**CAMPAIGN, "senders": ["s2"]})
    assert "no leads" in run([])


def test_people_who_should_not_be_contacted_are_caught():
    assert "suppressed" in run([lead()], suppressed=["fabrikam.example"])[0]
    assert "live campaign" in run([lead()], live=["dana@fabrikam.example"])[0]
    assert "duplicate" in run([lead(), lead(email="DANA@fabrikam.example")])[0]
    assert "not verified" in run([lead(email_status="catch_all")])[0]


def test_broken_personalization_is_caught():
    assert "first_name is empty" in run([lead(first_name="None")])[0]
    assert "leftover braces" in run([lead()], {**CAMPAIGN, "steps": ["Hi {first_name}"]})[0]


def test_pause_rules():
    assert should_pause(50, 1, 0) is None
    assert should_pause(20, 5, 0) == "several bounces early"
    assert should_pause(1000, 40, 0) == "bounce rate is too high"
    assert should_pause(1000, 5, 1) == "spam complaint"
