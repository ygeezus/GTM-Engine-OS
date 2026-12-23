import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from route import Router  # noqa: E402


def load(name):
    return json.loads((ROOT / "fixtures" / name).read_text())


def test_sample_decisions():
    router = Router(load("config.json"))
    got = {d["lead"]: (d["owner"], d["reason"]) for d in map(router.route, load("leads.json"))}
    assert got["L1"] == ("ana", "existing account owner")        # beats the enterprise rule
    assert got["L2"] == ("ben", "rule: enterprise")
    assert got["L3"] == ("ana", "rule: us mid-market")           # old owner is inactive
    assert got["L4"] == ("ben", "existing account owner")        # same company, same rep
    assert got["L5"][1] == "fallback: no rep available for us mid-market"
    assert got["L6"] == ("queue", "fallback: no rule matched")   # unknown size is not guessed


def test_inactive_fallback_is_rejected():
    config = load("config.json") | {"fallback": "cy"}
    with pytest.raises(ValueError):
        Router(config)
