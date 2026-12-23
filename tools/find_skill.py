#!/usr/bin/env python3
"""Find a skill by what you want to do.  python3 tools/find_skill.py route inbound leads"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def find(query: str, limit: int = 8) -> list[tuple[int, str, str]]:
    # Crude stems, so "route" also finds "routing"
    words = {re.sub(r"(ing|es|e|s)$", "", w) for w in re.findall(r"[a-z0-9]{3,}", query.lower())}
    hits = []
    for item in json.loads((ROOT / "skills/catalog.json").read_text()):
        text = (ROOT / "skills" / item["name"] / "SKILL.md").read_text().split("---")[1].lower()
        score = sum(3 * (w in item["name"]) + (w in text) for w in words)
        if score:
            hits.append((score, item["name"], item["summary"]))
    return sorted(hits, key=lambda h: (-h[0], h[1]))[:limit]


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for _, name, text in find(" ".join(sys.argv[1:])):
        print(f"/{name:<32}{text}")
