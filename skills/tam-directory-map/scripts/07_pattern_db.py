"""Email pattern database: learn each domain's address pattern from people we already hold with names + emails.

Our free stand-in for the "open-sourced email pattern database" the article cites (no public trace of it,
earlier searches). Inputs are any CSVs with first/last (or full) name + email: for example a people
file (1.8M lines), client lead lists, the Supabase lead DB export, the Apollo 93M dump when the drive is mounted.

Per domain: count which pattern made each address (tam_lib.EMAIL_PATTERNS), keep the top pattern, its share and
the sample size. Rows carrying a verifier status count only when the status is valid/deliverable. Free-mail
domains are skipped. Output merges into tam/_shared/email_patterns.csv, so every run adds to one shared DB.
08_prospeo_formats.py adds Prospeo's public per-company format pages to the same file.

Usage:
  python3 07_pattern_db.py --in <people.csv> [more.csv ...] [--min-n 1]
  python3 07_pattern_db.py --stats
"""
from __future__ import annotations

import argparse
import csv
import logging
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from tam_lib import FREE_MAIL, PATTERN_DB, infer_pattern, name_part, root_domain  # noqa: E402

csv.field_size_limit(sys.maxsize)
log = logging.getLogger("pattern_db")
FIRST = ("person_first_name", "first_name", "firstname", "first")
LAST = ("person_last_name", "last_name", "lastname", "last")
FULL = ("person_full_name", "full_name", "name")
EMAIL = ("email", "blitz_email", "work_email", "person_email", "email_address")
STATUS = ("email_status", "status", "verification_status", "mv_result", "mailtester_code", "result")
GOOD = {"valid", "deliverable", "ok", "verified", "safe"}
BAD = {"invalid", "undeliverable", "ko", "bounce", "bounced", "rejected"}


def pick(row: dict, keys: tuple) -> str:
    return next((row[k] for k in keys if row.get(k)), "")


def load_db() -> dict[str, dict]:
    if not PATTERN_DB.exists():
        return {}
    with PATTERN_DB.open(newline="", encoding="utf-8") as f:
        return {r["domain"]: r for r in csv.DictReader(f)}


def save_db(db: dict[str, dict]) -> None:
    PATTERN_DB.parent.mkdir(parents=True, exist_ok=True)
    fields = ["domain", "pattern", "share", "n", "second_pattern", "source", "example", "prospeo_pattern", "prospeo_percent"]
    with PATTERN_DB.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for d in sorted(db):
            w.writerow(db[d])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inputs", nargs="*", default=[])
    ap.add_argument("--min-n", type=int, default=1)
    ap.add_argument("--stats", action="store_true")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    db = load_db()
    if a.stats or not a.inputs:
        n = Counter(int(r.get("n") or 0) >= 3 for r in db.values())
        log.info("%d domains in %s (%d with n>=3, %d with a Prospeo format)", len(db), PATTERN_DB, n[True],
                 sum(bool(r.get("prospeo_pattern")) for r in db.values()))
        return
    counts: dict[str, Counter] = defaultdict(Counter)
    examples: dict[str, str] = {}
    seen = set()
    for path in a.inputs:
        rows = used = 0
        with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
            for row in csv.DictReader(f):
                rows += 1
                email = pick(row, EMAIL).strip().lower()
                if "@" not in email:
                    continue
                st = pick(row, STATUS).strip().lower()
                if st in BAD:
                    continue
                dom = root_domain(email)
                if not dom or dom in FREE_MAIL or email in seen:
                    continue
                f_, l_ = name_part(pick(row, FIRST)), name_part(pick(row, LAST))
                if not (f_ and l_):
                    parts = pick(row, FULL).split()
                    if len(parts) >= 2:
                        f_, l_ = name_part(parts[0]), name_part(parts[-1])
                pat = infer_pattern(email.split("@")[0], f_, l_)
                if not pat:
                    continue
                seen.add(email)
                counts[dom][pat] += 2 if st in GOOD else 1  # verified addresses weigh double
                examples.setdefault(dom, email)
                used += 1
        log.info("%s: %d rows, %d addresses matched a pattern", Path(path).name, rows, used)
    added = updated = 0
    for dom, c in counts.items():
        total = sum(c.values())
        if total < a.min_n:
            continue
        (p1, n1), *rest = c.most_common(2)
        old = db.get(dom, {})
        old_n = int(old.get("n") or 0)
        if old and old_n > total:
            continue  # keep the larger sample
        db[dom] = {**old, "domain": dom, "pattern": p1, "share": round(n1 / total, 3), "n": total,
                   "second_pattern": rest[0][0] if rest else "", "source": "own_data", "example": examples[dom]}
        updated += bool(old)
        added += not old
    save_db(db)
    log.info("pattern DB: +%d new, %d updated, %d domains total -> %s", added, updated, len(db), PATTERN_DB)


if __name__ == "__main__":
    main()
