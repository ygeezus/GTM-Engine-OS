#!/usr/bin/env python3
"""Check skill metadata, the generated catalog, relative links and accidental secrets."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SECRET = re.compile(r"(sk-(?:ant|or|proj)-[A-Za-z0-9_-]{20,}|pat-(?:na|eu)\d-[a-z0-9-]{30,}|xox[abp]-\d{8,}-[\w-]{10,}"
                    r"|AKIA[0-9A-Z]{16}|gh[ps]_[A-Za-z0-9]{36}|AIza[\w-]{35}|/Users/[a-z]+/)")
ALLOWED = {"skills/calibrated-judge/tests/test_jev_client.py"}  # fake keys that test redaction


def main() -> int:
    problems: list[str] = []
    for path in sorted((ROOT / "skills").glob("*/SKILL.md")):
        try:
            meta = yaml.safe_load(path.read_text().split("---")[1])
            if meta["name"] != path.parent.name or not meta["description"]:
                problems.append(f"{path.parent.name}: name or description is wrong")
        except Exception as error:  # noqa: BLE001
            problems.append(f"{path.parent.name}: cannot read metadata ({type(error).__name__})")
    listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True)
    for name in filter(None, listed.stdout.splitlines()):
        path = ROOT / name
        if not path.is_file():
            continue
        text = path.read_text(errors="ignore")
        if name not in ALLOWED and name != "tools/check_kit.py" and (hit := SECRET.search(text)):
            problems.append(f"{name}: looks like a secret or a private path ({hit.group(0)[:8]}...)")
        if path.suffix == ".md":
            body = re.sub(r"```.*?```", "", text, flags=re.S)
            for link in re.findall(r"\]\(([^)#\s]+)", body):
                if not re.match(r"[a-z]+:|[{<$]", link) and "{" not in link and not (path.parent / link).exists():
                    problems.append(f"{name}: broken link {link}")
    count = len(json.loads((ROOT / "skills/catalog.json").read_text()))
    if count != len(list((ROOT / "skills").glob("*/SKILL.md"))):
        problems.append("catalog is out of date, run make catalog")
    print("\n".join(problems) or f"kit OK: {count} skills")
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
