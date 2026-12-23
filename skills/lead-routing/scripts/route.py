#!/usr/bin/env python3
"""Explainable lead router. Rules run in order and every decision records its reason."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any


def matches(lead: dict[str, Any], when: dict[str, Any]) -> bool:
    for field, want in when.items():
        value = lead.get(field)
        if isinstance(want, dict):
            if value is None or value < want.get("min", float("-inf")) or value > want.get("max", float("inf")):
                return False
        elif value not in (want if isinstance(want, list) else [want]):
            return False
    return True


class Router:
    def __init__(self, config: dict[str, Any]) -> None:
        self.reps = config["reps"]
        self.rules = config["rules"]
        self.accounts = dict(config.get("account_owners", {}))
        self.fallback = config["fallback"]
        self.load: Counter[str] = Counter()
        if self.fallback not in self.reps or not self.reps[self.fallback].get("active"):
            raise ValueError("fallback must be an active rep")
        unknown = {r for rule in self.rules for r in rule["reps"]} - set(self.reps)
        if unknown:
            raise ValueError(f"rules name unknown reps: {sorted(unknown)}")

    def available(self, rep: str) -> bool:
        info = self.reps.get(rep, {})
        return bool(info.get("active")) and self.load[rep] < info.get("capacity", float("inf"))

    def route(self, lead: dict[str, Any]) -> dict[str, str]:
        domain = (lead.get("domain") or "").lower()
        owner = self.accounts.get(domain)
        # Account ownership ignores capacity: splitting an account costs more than one extra lead.
        if owner and self.reps.get(owner, {}).get("active"):
            return self._assign(lead, owner, "existing account owner", domain)
        for rule in self.rules:
            if matches(lead, rule["when"]):
                pool = [rep for rep in rule["reps"] if self.available(rep)]
                if pool:
                    rep = min(pool, key=lambda r: (self.load[r], rule["reps"].index(r)))
                    return self._assign(lead, rep, f"rule: {rule['name']}", domain)
                return self._assign(lead, self.fallback, f"fallback: no rep available for {rule['name']}", "")
        return self._assign(lead, self.fallback, "fallback: no rule matched", "")

    def _assign(self, lead: dict[str, Any], rep: str, reason: str, domain: str) -> dict[str, str]:
        self.load[rep] += 1
        if domain:
            self.accounts[domain] = rep
        return {"lead": str(lead["id"]), "owner": rep, "reason": reason}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--leads", type=Path, required=True)
    args = parser.parse_args()
    router = Router(json.loads(args.config.read_text()))
    decisions = [router.route(lead) for lead in json.loads(args.leads.read_text())]
    for d in decisions:
        print(f"{d['lead']:<8}{d['owner']:<10}{d['reason']}")
    fallback = sum(d["reason"].startswith("fallback") for d in decisions)
    print(f"\n{len(decisions)} routed, {fallback} to fallback")


if __name__ == "__main__":
    main()
