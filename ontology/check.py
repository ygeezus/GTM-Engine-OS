#!/usr/bin/env python3
"""Check that the ontology is internally consistent."""
from __future__ import annotations

import sys
from pathlib import Path

import yaml


def problems(data: dict) -> list[str]:
    out = []
    entities = data["entities"]
    for name, spec in entities.items():
        out += [f"{name}: missing {field}" for field in ("meaning", "key", "source_of_truth") if not spec.get(field)]
    for rel in data["relationships"]:
        out += [f"relationship uses unknown entity: {rel[end]}" for end in ("from", "to") if rel[end] not in entities]
    for name, stage in data["stages"].items():
        if name not in entities:
            out.append(f"stages for unknown entity: {name}")
        if sorted(stage["set_by_automation"] + stage["set_by_person"]) != sorted(stage["order"]):
            out.append(f"{name}: each stage needs exactly one kind of owner")
    for name, metric in data["metrics"].items():
        out += [f"{name}: missing {f}" for f in ("numerator", "denominator", "clock") if not metric.get(f)]
    return out


if __name__ == "__main__":
    found = problems(yaml.safe_load((Path(__file__).parent / "gtm.yaml").read_text()))
    print("\n".join(found) or "ontology OK")
    sys.exit(bool(found))
