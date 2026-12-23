#!/usr/bin/env python3
"""Compare a test with its control and say whether you know enough to decide."""
from __future__ import annotations

from math import sqrt


def interval(wins: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson interval: the range the true rate is likely to be in."""
    if total == 0:
        return 0.0, 1.0
    p = wins / total
    base = 1 + z * z / total
    mid = p + z * z / (2 * total)
    spread = z * sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    return max(0.0, (mid - spread) / base), min(1.0, (mid + spread) / base)


def decide(test: tuple[int, int], control: tuple[int, int], planned: int) -> str:
    """Each input is (positive outcomes, people contacted). `planned` is the size you chose in advance."""
    for wins, total in (test, control):
        if not 0 <= wins <= total:
            raise ValueError("outcomes cannot be more than people contacted")
    if min(test[1], control[1]) < planned:
        return "wait: the planned sample is not reached"
    low, high = interval(*test)
    c_low, c_high = interval(*control)
    if low > c_high:
        return "keep: clearly better than the control"
    if high < c_low:
        return "stop: clearly worse than the control"
    return "unclear: no reliable difference, so choose the simpler one"


if __name__ == "__main__":
    for name, test, control in (("hiring signal", (30, 600), (6, 600)), ("new subject line", (9, 600), (6, 600)), ("video sample", (3, 40), (0, 40))):
        print(f"{name:<18}{decide(test, control, 500)}")
