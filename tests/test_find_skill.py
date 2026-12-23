import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from find_skill import find  # noqa: E402


def top(query):
    return [name for _, name, _ in find(query, 3)]


def test_plain_requests_find_the_right_skill():
    assert "lead-routing" in top("route inbound leads")
    assert "lead-magnet-builder" in top("build a lead magnet")
    assert "win-loss-analysis" in top("why do we win and lose deals")
    assert "hubspot-operations" in top("change a hubspot workflow")
