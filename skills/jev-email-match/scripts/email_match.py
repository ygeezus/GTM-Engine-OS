#!/usr/bin/env python3
"""jev-email-match — check that an enriched email belongs to THIS person at THIS company.
It does not check deliverability. Run /email-verify (mails.so) or MillionVerifier for that.

Per row (one person, one email):
  1. Code checks (no model):
     - syntax, freemail (gmail.com, ...), role account (info@, sales@, ...)
     - domain relation: email domain vs company domain -> same | subdomain | different
     - local part vs name: 14 name patterns (first.last, flast, f.last, firstl, first, ...)
       after ASCII folding. A hit names the pattern.
  2. Jev only for what code cannot decide (one request per row, never batched):
     - same_organization Noul, asked only when the domains differ (rebrand, parent
       company, country domain: deloitte.co.uk for deloitte.com, meta.com for facebook.com)
     - local_part_is_person Noul, asked only when no name pattern matched (nicknames:
       bob.smith for Robert Smith, transliterations, a middle name used as first name)
  3. compose() in code -> em_verdict:
       match            same org + name pattern (code only, no call)
       likely_match     same org and Jev says the local part is this person, or a different
                        domain Jev says is the same org + name pattern
       role_account     info@, sales@, ... (a real inbox, not this person)
       freemail         gmail.com and similar (personal, not the company)
       mismatch         Jev says another organization, or the local part is not this person
       review           a middle band answer
       invalid          bad syntax or missing email
       no_name          no first or last name to compare (code only)

Backends: --backend auto (Jev when TYPESAFE_API_KEY exists; else Clef when the run fits in the
free Workers AI allowance; else Bedrock on AWS credits), jev, clef, bedrock, workers-ai. Cloudflare
calls are capped by scripts/lib/cf_budget.py. --mock and --dry-run need no key.

Usage:
  email_match.py --input leads.csv --output out.csv --mock --sample 0
  email_match.py --input leads.csv --output out.csv --sample 25
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "skills" / "jev-company-classifier" / "scripts"))

import jev_runner as jr  # noqa: E402
import backends as wa  # noqa: E402

log = logging.getLogger("jev")
VERSION = "1.0.0"
EMAIL_COLS = ("email", "work_email", "email_address", "verified_email", "person_email", "contact_email")
FIRST_COLS = ("first_name", "firstname", "first", "given_name")
LAST_COLS = ("last_name", "lastname", "last", "surname", "family_name")
FULL_COLS = ("full_name", "name", "person_name", "contact_name")
DOMAIN_COLS = ("company_domain", "domain", "website", "company_website", "url")
COMPANY_COLS = ("company_name_cleaned", "company_name", "company", "account_name", "organization")
TITLE_COLS = ("title", "job_title", "headline")

FREEMAIL = frozenset((
    "gmail.com", "googlemail.com", "yahoo.com", "yahoo.co.uk", "ymail.com", "hotmail.com", "hotmail.co.uk",
    "outlook.com", "live.com", "msn.com", "icloud.com", "me.com", "mac.com", "aol.com", "proton.me",
    "protonmail.com", "gmx.com", "gmx.de", "web.de", "mail.com", "yandex.com", "yandex.ru", "zoho.com",
    "qq.com", "163.com", "126.com", "naver.com", "orange.fr", "free.fr", "btinternet.com", "comcast.net",
    "verizon.net", "att.net", "sbcglobal.net", "fastmail.com", "hey.com", "tutanota.com"))
ROLE = frozenset((
    "info", "sales", "hello", "hi", "support", "help", "admin", "contact", "team", "office", "hr", "jobs",
    "careers", "marketing", "billing", "accounts", "accounting", "finance", "press", "media", "pr", "legal",
    "privacy", "noreply", "no-reply", "enquiries", "inquiries", "enquiry", "service", "customerservice",
    "orders", "booking", "bookings", "reception", "general", "mail", "webmaster", "partners", "partnerships",
    "studio", "design", "events", "invoice", "invoices", "ops", "operations", "security", "compliance"))
EMAIL_RX = re.compile(r"^[A-Za-z0-9._%+'-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

QUESTIONS = {
    "same_organization": {
        "type": "noul",
        "instructions": "Is `email.domain` a web domain of the same organization as `company.name` (`company.domain`)?",
        "criteria": {
            "true": "The email domain belongs to this company, its parent or group company, a country or regional "
                    "site of the same company, or its former or new brand name.",
            "false": "The email domain belongs to a different organization, such as another employer, a vendor, an "
                     "agency, a client, or an unrelated business with a similar name.",
        },
    },
    "local_part_is_person": {
        "type": "noul",
        "instructions": "Does `email.local_part` refer to the person `person.first_name` `person.last_name`?",
        "criteria": {
            "true": "The local part is this person's name, initials, nickname, a short form of the name, or the same "
                    "name in another spelling or alphabet.",
            "false": "The local part is a different person's name, a team or role word, or a word that is not this "
                     "person's name.",
        },
    },
}


def fold(s: str) -> str:
    """ASCII-fold and keep letters only: 'José-María' -> 'josemaria'."""
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", s)


def root_of(host: str) -> str:
    labels = host.split(".")
    two_part = len(labels) >= 3 and len(labels[-1]) == 2 and labels[-2] in (
        "co", "com", "org", "net", "ac", "gov", "edu", "ltd", "plc")
    return ".".join(labels[-3:] if two_part else labels[-2:])


def name_pattern(local: str, first: str, last: str) -> str:
    """Name the pattern the local part follows, or ''. Code only (Jev cannot count)."""
    lp = local.lower().split("+", 1)[0]
    flat = re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", lp).encode("ascii", "ignore").decode())
    f, l = fold(first), fold(last)
    if not flat or not (f or l):
        return ""
    sep = re.split(r"[._-]", lp)
    pats = []
    if f and l:
        pats += [("first.last", f + l), ("last.first", l + f), ("flast", f[0] + l), ("firstl", f + l[0]),
                 ("lastf", l + f[0]), ("fl", f[0] + l[0])]
        # Multi-part last names: "van der berg" -> any trailing chunk counts
        parts = [fold(x) for x in re.split(r"[\s-]+", last) if fold(x)]
        for p in parts[1:]:
            pats += [("first.lastpart", f + p), ("flastpart", f[0] + p)]
    if f:
        pats += [("first", f)]
    if l:
        pats += [("last", l)]
    for label, val in pats:
        if val and flat == val:
            return label
    # first + middle initial + last: john.q.public
    if f and l and len(sep) == 3 and fold(sep[0]) == f and fold(sep[2]) == l and len(fold(sep[1])) == 1:
        return "first.m.last"
    # A long first name truncated by the mail system: christopher -> chris.smith is NOT code
    # (that is a nickname), but christop.smith (8-char truncation) is.
    if f and l and len(sep) == 2 and len(fold(sep[0])) >= 5 and f.startswith(fold(sep[0])) and fold(sep[1]) == l:
        return "truncated_first.last"
    return ""


def split_full(full: str) -> tuple[str, str]:
    parts = [p for p in re.split(r"\s+", (full or "").strip()) if p]
    if len(parts) < 2:
        return (parts[0] if parts else ""), ""
    return parts[0], " ".join(parts[1:])


def code_facts(u: jr.Unit) -> dict:
    email = u.get(EMAIL_COLS).strip().lower()
    first, last = u.get(FIRST_COLS), u.get(LAST_COLS)
    if not (first and last):
        f2, l2 = split_full(u.get(FULL_COLS))
        first, last = first or f2, last or l2
    comp_dom = jr.norm_domain(u.get(DOMAIN_COLS))
    facts = {"email": email, "first": first, "last": last, "company_domain": comp_dom,
             "company": u.get(COMPANY_COLS), "title": u.get(TITLE_COLS)}
    if not email or not EMAIL_RX.match(email):
        return {**facts, "check": "invalid"}
    local, dom = email.rsplit("@", 1)
    facts.update({"local": local, "email_domain": dom})
    if dom in FREEMAIL:
        facts["check"] = "freemail"
    elif re.sub(r"[^a-z]", "", local.split("+", 1)[0]) in ROLE or local.split("+", 1)[0] in ROLE:
        facts["check"] = "role_account"
    else:
        facts["check"] = "person"
    if not comp_dom:
        facts["domain_relation"] = "no_company_domain"
    elif dom == comp_dom:
        facts["domain_relation"] = "same"
    elif root_of(dom) == root_of(comp_dom):
        facts["domain_relation"] = "subdomain"
    else:
        facts["domain_relation"] = "different"
    facts["name_pattern"] = name_pattern(local, first, last) if (first or last) else ""
    return facts


def compose(f: dict, answers: dict, th: dict) -> dict:
    p_org = (answers.get("same_organization") or {}).get("noul")
    p_per = (answers.get("local_part_is_person") or {}).get("noul")
    out = {"em_p_same_organization": round(p_org, 4) if isinstance(p_org, (int, float)) else "",
           "em_p_local_part_is_person": round(p_per, 4) if isinstance(p_per, (int, float)) else ""}
    org_ok = f["domain_relation"] in ("same", "subdomain") or (isinstance(p_org, (int, float)) and p_org >= th["hit"])
    org_no = isinstance(p_org, (int, float)) and p_org <= th["no"]
    per_ok = bool(f["name_pattern"]) or (isinstance(p_per, (int, float)) and p_per >= th["hit"])
    per_no = not f["name_pattern"] and isinstance(p_per, (int, float)) and p_per <= th["no"]
    code_org = f["domain_relation"] in ("same", "subdomain")
    if org_no:
        v, why = "mismatch", f"email domain {f['email_domain']} is another organization (p={p_org:.2f})"
    elif per_no:
        v, why = "mismatch", f"local part '{f['local']}' is not {f['first']} {f['last']} (p={p_per:.2f})"
    elif org_ok and per_ok:
        both_code = code_org and bool(f["name_pattern"])
        v = "match" if both_code else "likely_match"
        why = (f"domain {f['domain_relation']}" + (f" (p={p_org:.2f})" if not code_org else "")
               + f", local part {f['name_pattern'] or 'refers to the person (p=%.2f)' % p_per}")
    else:
        v, why = "review", f"middle band (org p={out['em_p_same_organization']}, person p={out['em_p_local_part_is_person']})"
    return {**out, "em_verdict": v, "em_reason": why}


OUTPUT_COLS = ["em_verdict", "em_reason", "em_check", "em_domain_relation", "em_name_pattern", "em_email_domain",
               "em_p_same_organization", "em_p_local_part_is_person", "em_backend", "em_model", "em_source",
               "em_input_tokens", "em_error", "em_version"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    jr.add_common_args(ap)
    ap.set_defaults(backend="auto")  # Jev; else Clef inside the free Cloudflare cap; else Bedrock
    ap.add_argument("--hit", type=float, default=0.7, help="Noul yes threshold (PLACEHOLDER, tune on labels)")
    ap.add_argument("--no", type=float, default=0.3, help="Noul no threshold (PLACEHOLDER, tune on labels)")
    args = ap.parse_args()
    jr.setup_logging(args.verbose)
    th = {"hit": args.hit, "no": args.no}
    rows, fields = jr.read_csv(args.input)
    # One unit per row: this checks a person's email, so rows are never grouped by company.
    units = [jr.Unit(f"row:{i}:{jr.clean(r.get(EMAIL_COLS[0]) or '')}", [r]) for i, r in enumerate(rows)]
    units = units[: args.sample] if args.sample else units
    qhash = jr.stable_hash({"q": QUESTIONS, "v": VERSION})
    backend = "mock" if args.mock else args.backend  # set to the real backend after build_client()
    facts: dict[str, dict] = {}

    def base(f: dict) -> dict:
        return {"em_check": f["check"], "em_domain_relation": f.get("domain_relation", ""),
                "em_name_pattern": f.get("name_pattern", ""), "em_email_domain": f.get("email_domain", ""),
                "em_backend": backend, "em_version": VERSION}

    def prepare(u: jr.Unit) -> jr.Prepared:
        f = facts[u.key] = code_facts(u)
        if f["check"] in ("invalid", "freemail", "role_account"):
            return jr.Prepared(code_result={**base(f), "jev_verdict": f["check"], "em_verdict": f["check"],
                                            "em_reason": f"code: {f['check']}. No model call"})
        if not (f["first"] or f["last"]):
            return jr.Prepared(code_result={**base(f), "jev_verdict": "no_name", "em_verdict": "no_name",
                                            "em_reason": "no person name on the row. No model call"})
        # A missing company domain is asked against the company name when there is one.
        need_org = f["domain_relation"] == "different" or (
            f["domain_relation"] == "no_company_domain" and bool(f.get("company")))
        need_per = not f["name_pattern"]
        if not need_org and not need_per:
            res = compose(f, {}, th)
            return jr.Prepared(code_result={**base(f), **res, "jev_verdict": res["em_verdict"]})
        state: dict = {"email": {"domain": f["email_domain"], "local_part": f["local"]},
                       "person": {k: v for k, v in (("first_name", f["first"]), ("last_name", f["last"]),
                                                    ("title", f["title"])) if v},
                       "company": {k: v for k, v in (("name", f["company"]), ("domain", f["company_domain"])) if v}}
        qs = {}
        if need_org:
            qs["same_organization"] = QUESTIONS["same_organization"]
        if need_per:
            qs["local_part_is_person"] = QUESTIONS["local_part_is_person"]
        return jr.Prepared(state=state, questions=qs, required=list(qs))

    def compose_unit(u: jr.Unit, answers: dict) -> dict:
        f = facts[u.key]
        res = compose(f, answers, th)
        return {**base(f), **res, "jev_verdict": res["em_verdict"]}

    def fail_columns(u: jr.Unit, err: str) -> dict:
        f = facts.get(u.key) or {"check": ""}
        return {**base(f), "jev_verdict": "failed", "em_verdict": "failed", "em_error": err[:300]}

    client = None
    if not args.dry_run:
        client = jr.build_client(args, units, prepare)
        backend = wa.backend_name(client)
    out_rows = jr.run(args, units=units, prepare=prepare, compose=compose_unit, questions_hash=qhash,
                      fail_columns=fail_columns, model_col="em_model", total_units=len(units),
                      output_columns=OUTPUT_COLS, client=client)
    if out_rows is None:
        return 0
    for r in out_rows:
        r["em_source"] = r.pop("jev_source", "")
        r["em_input_tokens"] = r.pop("jev_input_tokens", "")
        r.pop("jev_verdict", None)
    cols = fields + [c for c in OUTPUT_COLS if c not in fields]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    jr.write_csv(args.output, cols, out_rows)
    v = Counter(r["em_verdict"] for r in out_rows)
    log.info("verdicts: %s", dict(v))
    log.info("wrote %d rows -> %s", len(out_rows), args.output)
    return 1 if v.get("failed") else 0


if __name__ == "__main__":
    raise SystemExit(main())
