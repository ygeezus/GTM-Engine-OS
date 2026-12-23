"""jev_runner — shared CSV, checkpoint and run-loop code for the Jev skills.

Shared module. It lives in jev-company-classifier/scripts/. The jev-icp-scorer skill
imports it by path. Change it here only.

A skill gives the runner three functions:
  prepare(unit)          -> Prepared: the Jev request, or a code verdict (no call)
  compose(unit, answers) -> dict of output columns, from code only
  questions_hash         -> str, part of every cache fingerprint

The runner does the rest: groups CSV rows into companies, samples, dry-runs, calls
Jev with bounded concurrency, writes a resumable JSONL checkpoint, and joins the
output columns back onto every input row.

Checkpoint rules:
- Key = row_key(): "dom:<domain>", else "name:<normalized name>", else
  "row:<hash of the row>". The same function makes the key for the skip check
  and for the write (fix for the Mitchell resume bug: rows with no domain were
  re-called on every run).
- Only successful calls with every answer present are written. A failed call is
  never cached, so a re-run retries it.
- A cached answer is reused only when its fingerprint matches. The fingerprint is
  sha(model + questions_hash + state). A changed question, model or state calls again.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
import re
import sys
import threading
import time
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

import jev_client as jc

csv.field_size_limit(10**9)
log = logging.getLogger("jev")

DOMAIN_COLS = ("company_domain", "domain", "website", "company_website", "url", "web_domain")
NAME_COLS = ("company_name_cleaned", "company_name", "name", "account_name")
PAGES_STORE = jc.REPO / "database" / "website-profiles" / "pages.jsonl"
# Hosts that are not a company's own site. A row whose only "domain" is one of these
# is keyed by company name instead, so different companies never merge into one unit.
NON_COMPANY_HOSTS = ("linkedin.com", "facebook.com", "instagram.com", "twitter.com", "x.com", "youtube.com",
                     "tiktok.com", "linktr.ee", "google.com", "wixsite.com", "medium.com", "github.com",
                     "crunchbase.com", "yelp.com", "bit.ly", "lnkd.in", "t.co", "goo.gl", "tinyurl.com")


def is_non_company_host(host: str) -> bool:
    return any(host == h or host.endswith("." + h) for h in NON_COMPANY_HOSTS)


# ── small helpers ─────────────────────────────────────────────────────────────
def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(text: str, n: int = 16) -> str:
    return hashlib.sha256(text.encode("utf-8", "ignore")).hexdigest()[:n]


def stable_hash(obj: object) -> str:
    return sha(json.dumps(obj, sort_keys=True, ensure_ascii=False))


def norm_domain(value: str) -> str:
    """URL, domain, or email -> bare lowercase host without www. Empty if not a host."""
    v = (value or "").strip().lower()
    if not v:
        return ""
    if "@" in v and "/" not in v:
        v = v.split("@", 1)[1]
    if "://" not in v:
        v = "http://" + v
    host = (urlparse(v).netloc or "").split(":")[0].strip(".")
    if host.startswith("www."):
        host = host[4:]
    return host if "." in host and " " not in host else ""


def norm_name(value: str) -> str:
    """NFKC + casefold. Keeps Unicode letters and digits, so 'São Paulo' and CJK names survive."""
    v = unicodedata.normalize("NFKC", value or "").casefold()
    return re.sub(r"\s+", " ", re.sub(r"[^\w ]+|_", " ", v)).strip()


# ── headcount (code turns numbers into words; shared by both skills) ─────────
_NUM = r"\d[\d,]*(?:\.\d+)?"


def _to_int(tok: str) -> int:
    return int(round(float(tok.replace(",", ""))))


def employees_upper(raw: str) -> int | None:
    """Upper bound of a headcount value. '1-10' -> 10, '2-10' -> 10, '11-50' -> 50,
    '8.0' -> 8, '10,001+' -> None (open band, large), 'unknown' -> None."""
    raw = (raw or "").strip()
    nums = [_to_int(x) for x in re.findall(_NUM, raw)]
    if not nums:
        return None
    if "+" in raw and len(nums) == 1:
        return None
    return max(nums)


def employees_lower(raw: str) -> int | None:
    nums = [_to_int(x) for x in re.findall(_NUM, (raw or "").strip())]
    return min(nums) if nums else None


SIZE_BANDS = ((10, "10 or fewer employees"), (50, "11-50 employees"), (200, "51-200 employees"),
              (1000, "201-1,000 employees"), (5000, "1,001-5,000 employees"), (10000, "5,001-10,000 employees"))


def size_band(raw: str) -> str:
    """A headcount value as words. Raw numbers, floats and bands map to one fixed band.
    An open band ('10,001+') keeps its lower bound. Text that is not a number is dropped."""
    raw = (raw or "").strip()
    upper = employees_upper(raw)
    if upper is None:
        lower = employees_lower(raw)
        if lower is not None and "+" in raw:
            return f"more than {lower - 1:,} employees" if lower > 1 else "more than 1 employee"
        return ""
    for hi, label in SIZE_BANDS:
        if upper <= hi:
            return label
    return "more than 10,000 employees"


# ── answer validation (M1: never cache a malformed answer) ────────────────────
def answer_problem(question: dict, answer: object) -> str:
    """Empty string when the answer is valid for its question type, else the defect."""
    if not isinstance(answer, dict):
        return "missing"
    t = question.get("type")
    def num(v: object, lo: float, hi: float) -> bool:
        return isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= float(v) <= hi
    if t == "noul":
        return "" if num(answer.get("noul"), 0, 1) else "noul value missing or out of range"
    if t == "choice":
        opts = set((question.get("criteria") or {}).keys())
        probs = answer.get("probabilities")
        if answer.get("choice") not in opts:
            return "choice missing or not an option"
        if not isinstance(probs, dict) or not probs or not all(num(v, 0, 1) for v in probs.values()):
            return "choice probabilities missing"
        if not num(answer.get("confidence"), 0, 1):
            return "choice confidence missing"
        return ""
    if t == "score":
        n = len(question.get("criteria") or [])
        if not num(answer.get("score"), 0, max(0, n - 1)):
            return "score value missing or out of range"
        if not num(answer.get("confidence"), 0, 1):
            return "score confidence missing"
        return ""
    return f"unknown question type {t}"


def answers_problems(questions: dict, answers: dict, required: list[str]) -> list[str]:
    out = []
    for qid in required:
        prob = answer_problem(questions.get(qid) or {}, (answers or {}).get(qid))
        if prob:
            out.append(f"{qid}: {prob}")
    return out


def is_failed(cols: dict) -> bool:
    return cols.get("jev_verdict") == "failed" or cols.get("jev_status") == "failed"


def clean(value: object) -> str:
    v = str(value or "").strip()
    return "" if v.lower() in ("", "null", "none", "nan", "n/a", "[]", "{}") else v


def first_value(row: dict, cols: tuple[str, ...] | list[str]) -> str:
    for c in cols:
        v = clean(row.get(c))
        if v:
            return v
    return ""


def row_key(row: dict, domain_cols: tuple[str, ...] = DOMAIN_COLS, name_cols: tuple[str, ...] = NAME_COLS) -> str:
    """One stable key per company. Used for grouping, the skip check and the write."""
    for c in domain_cols:
        d = norm_domain(row.get(c) or "")
        if d and not is_non_company_host(d):
            return f"dom:{d}"
    n = norm_name(first_value(row, name_cols))
    if n:
        return f"name:{n}"
    return "row:" + stable_hash({k: row[k] for k in sorted(row)})


def truncate(text: str, cap: int) -> str:
    text = text or ""
    return text if len(text) <= cap else text[:cap].rsplit(" ", 1)[0]


# ── CSV ───────────────────────────────────────────────────────────────────────
def read_csv(path: Path) -> tuple[list[dict], list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = [dict(r) for r in reader]
        return rows, list(reader.fieldnames or [])


WEB_EVIDENCE_COLUMNS = ("jev_citations", "jev_own_domain_cited")  # set only by web-grounded backends (parallel)


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(fieldnames) + [c for c in WEB_EVIDENCE_COLUMNS
                                     if c not in fieldnames and any(r.get(c) for r in rows)]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore", quoting=csv.QUOTE_MINIMAL)
        w.writeheader()
        for r in rows:
            w.writerow(r)


@dataclass
class Unit:
    """One company: its key and every input row that belongs to it."""
    key: str
    rows: list[dict]

    @property
    def domain(self) -> str:
        return self.key[4:] if self.key.startswith("dom:") else ""

    def get(self, cols: tuple[str, ...] | list[str]) -> str:
        """First non-empty value across the company's rows, in column order."""
        for c in cols:
            for r in self.rows:
                v = clean(r.get(c))
                if v:
                    return v
        return ""

    def values(self, cols: tuple[str, ...] | list[str], limit: int = 20) -> list[str]:
        """Unique non-empty values across rows (for person-level fields like titles)."""
        seen: list[str] = []
        for r in self.rows:
            for c in cols:
                v = clean(r.get(c))
                if v and v not in seen:
                    seen.append(v)
                    if len(seen) >= limit:
                        return seen
        return seen


def group_units(rows: list[dict]) -> list[Unit]:
    order: list[str] = []
    by: dict[str, list[dict]] = {}
    for r in rows:
        k = row_key(r)
        if k not in by:
            by[k] = []
            order.append(k)
        by[k].append(r)
    return [Unit(k, by[k]) for k in order]


# ── website text from the shared scrape store (read-only) ─────────────────────
DNS_DEAD = ("nodename nor servname", "name or service not known", "getaddrinfo",
            "no address associated", "nxdomain", "name resolution")


def load_pages(domains: set[str], store: Path = PAGES_STORE) -> dict[str, dict]:
    """Latest scrape record per domain from the company-icp-classifier store. Read-only."""
    out: dict[str, dict] = {}
    if not domains or not store.exists():
        return out
    with store.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            # Cheap pre-filter before JSON parse.
            m = re.match(r'\{"domain": "([^"]+)"', line)
            if m and m.group(1) not in domains:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("domain") in domains:
                out[rec["domain"]] = rec
    return out


def homepage_text(rec: dict, cap: int) -> str:
    """Homepage text first, then other pages. Drops repeated lines (menus, footers)."""
    if not rec or not rec.get("pages"):
        return ""
    seen: set[str] = set()
    parts: list[str] = []
    total = 0
    for p in rec["pages"]:
        for ln in (p.get("text") or "").splitlines():
            k = ln.strip()
            if len(k) < 2 or k.lower() in seen:
                continue
            seen.add(k.lower())
            parts.append(k)
            total += len(k) + 1
            if total >= cap:
                return truncate("\n".join(parts), cap)
    return truncate("\n".join(parts), cap)


def site_status_from_pages(rec: dict | None) -> str:
    """dead | blocked | thin | ok | unknown. Only DNS failure means 'dead'."""
    if not rec:
        return "unknown"
    err = (rec.get("error") or "").lower()
    if rec.get("home_status", 0) == 0 and any(s in err for s in DNS_DEAD):
        return "dead"
    if rec.get("home_status", 0) >= 400 or (rec.get("home_status", 0) == 0 and not rec.get("pages")):
        return "blocked"
    return "ok" if rec.get("pages") else "thin"


# ── checkpoint ────────────────────────────────────────────────────────────────
class Checkpoint:
    """Append-only JSONL of successful Jev answers. Latest record per key wins."""

    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.Lock()
        self.records: dict[str, dict] = {}
        if path.exists():
            with path.open(encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if rec.get("ok") is True and rec.get("key"):
                        self.records[rec["key"]] = rec

    def get(self, key: str, fingerprint: str) -> dict | None:
        rec = self.records.get(key)
        return rec if rec and rec.get("fingerprint") == fingerprint else None

    def put(self, rec: dict) -> None:
        if rec.get("ok") is not True:
            raise ValueError("refusing to cache a failed row")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.lock, self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            self.records[rec["key"]] = rec


# ── run loop ──────────────────────────────────────────────────────────────────
@dataclass
class Prepared:
    """What to do for one unit. Either a Jev request, or a code verdict with no call."""
    state: dict | None = None
    questions: dict | None = None
    code_result: dict | None = None
    required: list[str] = field(default_factory=list)  # answer ids that must be present


def add_common_args(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--input", required=True, type=Path, help="input CSV")
    ap.add_argument("--output", required=True, type=Path, help="output CSV (input rows + jev_* columns)")
    ap.add_argument("--sample", type=int, default=25,
                    help="process only the first N unique companies (default 25). 0 = all rows")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the exact request JSON for the first row that needs a call. No network")
    ap.add_argument("--mock", action="store_true", help="deterministic fake answers. No key, no network")
    ap.add_argument("--model", default=jc.DEFAULT_MODEL, help=f"pinned Jev model id (default {jc.DEFAULT_MODEL})")
    ap.add_argument("--backend", choices=("auto", "jev", "bedrock-decider", "bedrock", "clef", "workers-ai", "parallel", "jev-openrouter"),
                    default="auto",
                    help="auto (default: Jev if TYPESAFE_API_KEY exists, else bedrock-decider), jev, bedrock-decider "
                         "(Jev-style logprob decisions on AWS Bedrock; --model nvidia.nemotron-nano-12b-v2 first pass, "
                         "qwen.qwen3-32b-v1:0 second pass), bedrock (gpt-oss-120b LLM), clef / workers-ai (Cloudflare, "
                         "off unless ALLOW_CLOUDFLARE=1), parallel (Parallel Decisions: web-grounded, $1 per 1,000 "
                         "requests, PARALLEL_MAX_USD cap, default $1), jev-openrouter (TypeSafe Jev via OpenRouter, "
                         "OPENROUTER_API_KEY, --model typesafe/jev-1.13 default, OPENROUTER_MAX_USD cap, default $2). "
                         "Thresholds are per backend")
    ap.add_argument("--workers", type=int, default=16, help="parallel requests (default 16)")
    ap.add_argument("--rps", type=float, default=jc.MAX_RPS, help=f"request rate cap, max {jc.MAX_RPS:.0f}/s")
    ap.add_argument("--text-cap", type=int, default=3000, help="max homepage characters in the state (default 3000)")
    ap.add_argument("--checkpoint", type=Path, help="JSONL checkpoint (default <output>.checkpoint.jsonl)")
    ap.add_argument("--timeout", type=float, default=30.0, help="per-request timeout in seconds")
    ap.add_argument("-v", "--verbose", action="store_true")



def own_domain_cited(domain: str, urls: list[str]) -> str:
    """yes / no: did any citation come from the company's own domain (or a subdomain of it)."""
    from urllib.parse import urlparse

    d = (domain or "").lower().removeprefix("www.")
    if not d:
        return ""
    for url in urls or []:
        h = (urlparse(url).hostname or "").lower().removeprefix("www.")
        if h == d or h.endswith("." + d) or d.endswith("." + h):
            return "yes"
    return "no"

def setup_logging(verbose: bool) -> None:
    logging.basicConfig(level=logging.DEBUG if verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s", stream=sys.stderr)
    logging.getLogger("httpx").setLevel(logging.WARNING)


def build_client(args: argparse.Namespace, units: list[Unit], prepare: Callable[[Unit], "Prepared"],
                 mock_low: frozenset[str] = frozenset()):
    """The model client for --backend. auto = Jev with a key, else bedrock-decider."""
    if getattr(args, "backend", "jev") == "jev":
        return jc.make_client(mock=args.mock, model=args.model, rps=args.rps, timeout=args.timeout,
                              mock_low=mock_low)
    import backends as wa  # lazy: the Jev-only path never loads it

    est = None  # auto no longer sizes the run: it never picks Cloudflare
    return wa.make_backend_client(args.backend, mock=args.mock, model=args.model, rps=args.rps,
                                  timeout=args.timeout, mock_low=mock_low, est_tokens_per_call=est,
                                  n_calls=len(units))


def run(args: argparse.Namespace, *, units: list[Unit], prepare: Callable[[Unit], Prepared],
        compose: Callable[[Unit, dict], dict], questions_hash: str, fail_columns: Callable[[Unit, str], dict],
        model_col: str = "jev_model", total_units: int | None = None,
        mock_low: frozenset[str] = frozenset(), output_columns: list[str] | tuple[str, ...] = (),
        client=None) -> list[dict] | None:
    """Run the skill over units. Returns output rows, or None after a dry run.

    `client` is optional. Pass any object with ask(state, questions), close() and a
    usage meter to use another backend (for example a Workers AI adapter that returns
    Jev-shaped answers). The default is the Jev client from jev_client.make_client()."""
    if args.workers < 1:
        raise SystemExit("--workers must be at least 1")
    if args.dry_run:
        for u in units:
            p = prepare(u)
            if p.code_result is None:
                payload = jc.build_payload(p.state or {}, p.questions or {}, args.model)
                sys.stdout.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
                log.info("dry run: key=%s est_input_tokens=%d est_cost_usd=%.8f (no network call made)",
                         u.key, jc.estimate_tokens(payload), jc.cost_usd(jc.estimate_tokens(payload)))
                return None
        log.info("dry run: no row needs a Jev call (every row was decided by code gates)")
        return None

    ckpt = Checkpoint(args.checkpoint or args.output.with_suffix(".checkpoint.jsonl"))
    if client is None:
        client = build_client(args, units, prepare, mock_low)
    results: dict[str, dict] = {}
    stats = Counter()
    stats_lock = threading.Lock()
    t0 = time.monotonic()

    def bump(name: str) -> None:
        with stats_lock:
            stats[name] += 1

    def failed(u: Unit, msg: str, model: str) -> tuple[str, dict]:
        bump("failed")
        log.warning("row failed key=%s: %s", u.key, msg)
        try:
            cols = fail_columns(u, msg)
        except Exception as exc:  # noqa: BLE001 - a broken fail_columns must not stop the run
            cols = {"jev_verdict": "failed", "jev_status": "failed", "jev_error": f"{msg} | {type(exc).__name__}"}
        return u.key, {**cols, model_col: model, "jev_source": "failed"}

    def work_inner(u: Unit) -> tuple[str, dict]:
        p = prepare(u)
        if p.code_result is not None:
            bump("code_gated")
            return u.key, {**p.code_result, model_col: args.model, "jev_source": "code"}
        qs = p.questions or {}
        # Mock mode is part of the fingerprint, so a live run never reuses mock answers.
        # A Parallel answer uses web evidence, so it must never be served as a Jev cache hit (or the reverse).
        # Never reuse answers across backends that share the default --model string: a bedrock / clef run
        # also writes "jev-1.13.0" into its fingerprint, so real-Jev runs key on the OpenRouter model id.
        be = getattr(args, "backend", "")
        fp_model = ("parallel-decisions-fast" if be == "parallel"
                    else (args.model if args.model.startswith("typesafe/") else "typesafe/jev-1.13") if be == "jev-openrouter"
                    else args.model)
        fp = sha(fp_model + "|" + questions_hash + "|" + stable_hash(p.state) + "|" + stable_hash(qs)
                 + ("|mock" if args.mock else "|live"))
        hit = ckpt.get(u.key, fp)
        if hit and not answers_problems(qs, hit.get("answers") or {}, p.required):
            cols = compose(u, hit["answers"])
            if not is_failed(cols):
                bump("cache_hit")
                hc = hit.get("citations")
                extra = ({"jev_citations": " | ".join(hc[:8]), "jev_own_domain_cited": own_domain_cited(u.domain, hc)}
                         if isinstance(hc, list) else {})
                return u.key, {**cols, model_col: hit.get("model", args.model), **extra,
                               "jev_source": "cache", "jev_input_tokens": hit.get("input_tokens", "")}
        try:
            body = client.ask(p.state or {}, qs)
        except jc.JevError as exc:
            return failed(u, f"jev call failed (status {exc.status}): {exc}", args.model)
        answers = body.get("answers") if isinstance(body.get("answers"), dict) else {}
        model = str(body.get("model") or args.model)
        problems = answers_problems(qs, answers, p.required)
        if problems:
            # A missing or malformed answer is a failure, never a "no". Not cached.
            return failed(u, "bad answers: " + "; ".join(problems)[:280], model)
        cols = compose(u, answers)
        if is_failed(cols):
            return failed(u, "compose failed: " + str(cols.get("jev_reason") or cols.get("icp_reason") or ""), model)
        tokens = (body.get("usage") or {}).get("input_tokens", "") if isinstance(body.get("usage"), dict) else ""
        cites = body.get("citations") if isinstance(body.get("citations"), list) else None
        extra = {}
        if cites is not None:  # web-grounded backends (parallel) only
            extra = {"jev_citations": " | ".join(cites[:8]),
                     "jev_own_domain_cited": own_domain_cited(u.domain, cites)}
        ckpt.put({"key": u.key, "ok": True, "fingerprint": fp, "model": model, "answers": answers,
                  "input_tokens": tokens, "mock": bool(body.get("_mock")), "at": now(),
                  **({"citations": cites} if cites is not None else {})})
        bump("called")
        return u.key, {**cols, model_col: model, **extra,
                       "jev_source": "mock" if body.get("_mock") else "api", "jev_input_tokens": tokens}

    def work(u: Unit) -> tuple[str, dict]:
        # M6: any exception fails this row only. The run continues and the CSV is written.
        try:
            return work_inner(u)
        except Exception as exc:  # noqa: BLE001
            return failed(u, f"{type(exc).__name__}: {str(exc)[:200]}", args.model)

    try:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futs = {pool.submit(work, u): u for u in units}
            for n, fut in enumerate(as_completed(futs), 1):
                key, cols = fut.result()
                results[key] = cols
                if n % 100 == 0 or n == len(units):
                    log.info("progress %d/%d (%.1fs)", n, len(units), time.monotonic() - t0)
    finally:
        client.close()

    log.info("units=%d called=%d cache_hit=%d code_gated=%d failed=%d",
             len(units), stats["called"], stats["cache_hit"], stats["code_gated"], stats["failed"])
    log.info("usage: %s%s", client.usage.summary(), "  [MOCK: no real tokens billed]" if args.mock else "")
    if total_units and stats["called"] and hasattr(client.usage, "projection"):
        log.info("cost projection: %s", client.usage.projection(stats["called"], total_units))
    elif total_units and stats["called"]:
        log.info("cost projection: %s", extrapolate_cost(client.usage, stats["called"], total_units))
    # N6: blank every skill output column first, so a re-run on a skill's own output
    # never keeps a stale value that the new result does not set.
    blank = {c: "" for c in output_columns}
    out_rows: list[dict] = []
    for u in units:
        cols = results.get(u.key, {})
        for r in u.rows:
            out_rows.append({**r, **blank, **cols})
    return out_rows


def extrapolate_cost(usage: jc.Usage, units_called: int, total_units: int) -> str:
    if not units_called:
        return "no calls made"
    per = usage.input_tokens / units_called
    return (f"avg {per:.0f} input tokens per company -> full list of {total_units} companies "
            f"~{per * total_units:.0f} tokens ~${jc.cost_usd(int(per * total_units)):.4f}")
