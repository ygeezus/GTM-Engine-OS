import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from scoreboard import decide, interval  # noqa: E402


def test_small_samples_wait_however_good_they_look():
    assert decide((5, 20), (0, 20), 500).startswith("wait")


def test_clear_results_are_called():
    assert decide((30, 600), (6, 600), 500).startswith("keep")
    assert decide((6, 600), (30, 600), 500).startswith("stop")


def test_a_small_gap_is_not_a_win():
    assert decide((9, 600), (6, 600), 500).startswith("unclear")


def test_bad_input_is_refused():
    with pytest.raises(ValueError):
        decide((5, 2), (1, 10), 1)


def test_interval_stays_in_range():
    assert interval(0, 0) == (0.0, 1.0)
    low, high = interval(0, 50)
    assert low == 0 and 0 < high < 0.1
