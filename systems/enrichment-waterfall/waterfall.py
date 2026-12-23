#!/usr/bin/env python3
"""Ask providers in order, stop at the first valid answer, keep the source and never pass the budget."""
from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

EMAIL = re.compile(r"^[^@\s]+@([^@\s]+\.[^@\s]+)$")


@dataclass
class Provider:
    name: str
    cost: float
    lookup: Callable[[dict[str, Any]], dict[str, Any] | None]


@dataclass
class Waterfall:
    providers: list[Provider]
    budget: float
    archive: Path | None = None
    spent: float = 0.0
    stats: dict[str, dict[str, int]] = field(default_factory=dict)

    def find(self, person: dict[str, Any]) -> dict[str, Any]:
        """Return the answer with its source, or the reason there is none."""
        errors = []
        for p in self.providers:
            s = self.stats.setdefault(p.name, {"asked": 0, "found": 0, "rejected": 0, "failed": 0})
            if self.spent + p.cost > self.budget + 1e-9:
                return {"status": "stopped", "reason": "budget reached"}
            s["asked"] += 1
            self.spent += p.cost  # count it before the call, because failed calls can still be billed
            try:
                raw = p.lookup(person)
            except Exception as error:  # noqa: BLE001
                s["failed"] += 1
                errors.append(f"{p.name}: {type(error).__name__}")
                continue
            self._save(p.name, person, raw)
            if not raw or not raw.get("email"):
                continue
            problem = self.validate(person, raw)
            if problem:
                s["rejected"] += 1
                continue
            s["found"] += 1
            return {"status": "found", "email": raw["email"].lower(), "source": p.name}
        # An outage is not the same as "this person has no email".
        return {"status": "retry", "reason": "; ".join(errors)} if errors else {"status": "not_found"}

    @staticmethod
    def validate(person: dict[str, Any], raw: dict[str, Any]) -> str | None:
        match = EMAIL.match(raw["email"].strip().lower())
        if not match:
            return "not an email"
        domain = person["domain"].lower()
        if match[1] != domain and not match[1].endswith("." + domain):
            return "different company"
        return None

    def run(self, people: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
        return [{**person, **self.find(person)} for person in people]

    def _save(self, provider: str, person: dict[str, Any], raw: Any) -> None:
        if self.archive:
            self.archive.parent.mkdir(parents=True, exist_ok=True)
            with self.archive.open("a") as f:
                f.write(json.dumps({"provider": provider, "input": person, "raw": raw}) + "\n")


if __name__ == "__main__":
    def crm(p): return {"email": "dana@northwind.example"} if p["name"] == "Dana" else None
    def first(p): return {"email": "lee@old-employer.example"} if p["name"] == "Lee" else None
    def second(p): return {"email": f"{p['name'].lower()}@{p['domain']}"} if p["name"] != "Ari" else None
    w = Waterfall([Provider("crm", 0, crm), Provider("provider_a", 1, first), Provider("provider_b", 3, second)], budget=20)
    for row in w.run([{"name": n, "domain": d} for n, d in (("Dana", "northwind.example"), ("Lee", "fabrikam.example"), ("Ari", "contoso.example"))]):
        print(f"{row['name']:<6}{row['status']:<11}{row.get('email', ''):<28}{row.get('source', row.get('reason', ''))}")
    print(f"\ncredits used: {w.spent:g}  {json.dumps(w.stats)}")
