"""Off-LinkedIn contacts: turn names found on sites (team_names), Google review replies, bbb.org, award data,
news or Exa into email guesses, and learn the pattern per domain so the next person needs no guessing.

Order per person: the domain's verified pattern (learn cache) -> the shared pattern DB
(tam/_shared/email_patterns.csv, from 07 / 08) -> patterns seen in the site's own emails ->
first@, first.last@, firstlast@, flast@, firstl@, first_last@, last@.

guess  : writes one row per (person, candidate) with guess_rank. Verify with the client's verifier
         (/email-verify mails.so), deliverable-only. Validate rank 1 first,
         move to rank 2 only for people whose rank 1 failed.
learn  : feed the verifier output back (columns email + status). Valid hits save the pattern at domain level
         in <out dir>/cache/email_patterns.jsonl. Misses are saved too.

Usage:
  python3 06_email_guess.py guess --in out/cad-data/companies_sites.csv --out out/cad-data/email_guesses.csv
  python3 06_email_guess.py learn --verified verified.csv --cache out/cad-data/cache/email_patterns.jsonl
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from tam_lib import EMAIL_PATTERNS, greeting, PATTERN_DB, JsonlCache, infer_pattern, read_csv, render_pattern, root_domain, write_csv  # noqa: E402

log = logging.getLogger("email_guess")
PATTERNS = EMAIL_PATTERNS[:7]  # common-first fallback when the domain has no data
VALID = {"valid", "deliverable", "ok", "1"}


def ascii_lower(s: str) -> str:
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower())


def split_name(full: str) -> tuple[str, str]:
    parts = [p for p in re.sub(r"\b(jr|sr|ii|iii|iv|pe|p\.e\.|phd|mba|aia|cpa)\b\.?", "", full or "", flags=re.I).split() if p]
    return (ascii_lower(parts[0]), ascii_lower(parts[-1])) if len(parts) >= 2 else ("", "")


render = render_pattern
infer = infer_pattern


def guess(a: argparse.Namespace) -> None:
    cache = JsonlCache(Path(a.out).parent / "cache" / "email_patterns.jsonl")
    shared = {}
    if PATTERN_DB.exists():
        import csv as _csv
        with PATTERN_DB.open(newline="", encoding="utf-8") as fh:
            shared = {r["domain"]: r for r in _csv.DictReader(fh)}
    out = []
    for r in read_csv(a.inp):
        dom = root_domain(r.get("domain"))
        try:
            people = json.loads(r.get("team_names") or "[]")
        except json.JSONDecodeError:
            people = []
        if not dom or not people:
            continue
        known = (cache.get(dom) or {}).get("pattern", "")
        sh = shared.get(dom, {})
        db_pats = [p for p in (sh.get("pattern"), sh.get("second_pattern"), sh.get("prospeo_pattern")) if p]
        site_locals = [e.split("@")[0] for e in (r.get("emails") or "").split(";") if e]
        seen_pats = []
        for p in people:
            f, l = split_name(p.get("full_name", ""))
            for loc in site_locals:
                pat = infer(loc, f, l) if f else ""
                if pat and pat not in seen_pats:
                    seen_pats.append(pat)
        order = list(dict.fromkeys(([known] if known else []) + db_pats + seen_pats + PATTERNS))
        for p in people:
            f, l = split_name(p.get("full_name", ""))
            if not f or not l:
                continue
            for rank, pat in enumerate(order[: (1 if known else a.max_guesses)], 1):
                out.append({"company_name": r.get("company_name"), "domain": dom, "full_name": p.get("full_name"),
                            "title": p.get("title", ""), "first_name": f.title(), "last_name": l.title(), "greeting": greeting(f),
                            "email": f"{render(pat, f, l)}@{dom}", "pattern": pat, "guess_rank": rank,
                            "pattern_source": "saved" if pat == known else "pattern_db" if pat in db_pats
                            else "site" if pat in seen_pats else "common",
                            "contact_source": "website_team_page"})
    write_csv(a.out, out)
    log.info("%d guesses for %d people -> %s", len(out), len({(g['domain'], g['full_name']) for g in out}), a.out)


def learn(a: argparse.Namespace) -> None:
    cache = JsonlCache(a.cache)
    saved = 0
    for r in read_csv(a.verified):
        email, status = (r.get("email") or "").lower(), (r.get("status") or r.get("result") or "").lower()
        dom = root_domain(email)
        if not dom:
            continue
        if status in VALID and r.get("pattern"):
            cache.put(dom, {"pattern": r["pattern"], "example": email, "status": status})
            saved += 1
        elif not cache.get(dom):
            cache.put(dom + "|miss|" + email, {"status": status})
    log.info("saved %d domain patterns -> %s", saved, a.cache)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("guess")
    g.add_argument("--in", dest="inp", required=True)
    g.add_argument("--out", required=True)
    g.add_argument("--max-guesses", type=int, default=5)
    lr = sub.add_parser("learn")
    lr.add_argument("--verified", required=True)
    lr.add_argument("--cache", required=True)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    guess(a) if a.cmd == "guess" else learn(a)


if __name__ == "__main__":
    main()
