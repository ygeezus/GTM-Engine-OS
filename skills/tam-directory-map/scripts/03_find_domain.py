"""Find each company's website. Waterfall by reliability x cost: free and cheap first, paid only on leftovers.

  1. Rows that already carry a domain/website keep it (still relevance-checked with --recheck).
  2. Clearbit Autocomplete (free, no key) on the company name -> up to 3 candidate domains.
  3. DNS waterfall: guess domains from the name, like email guessing (smithpaving.com, smithpavinginc.com,
     smith-paving.com, initials + suffix, .net/.us/.co). Keep guesses that resolve.
  4. Fetch each candidate homepage. Drop parked/for-sale pages and pages under 50 characters.
  5. Relevance prompt on each surviving candidate: prompts/domain-relevance.md (verbatim) for gov rows,
     prompts/domain-relevance-generic.md (labeled adaptation) for other sources.
     Accept the first "yes". Clearbit alone is not trusted: "Electric Boat" returns an association.
  6. No match -> domain_status=needs_maps. Google Places / Maps is the paid last step; ask before running it.

Spend cap in code: --max-llm-calls (default 2000). Cache: <out dir>/cache/domain_find.jsonl (misses cached too).

Usage:
  python3 03_find_domain.py --in out/cad-data/companies.csv --out out/cad-data/companies_domains.csv \
      --market cad-data [--limit 50] [--workers 16]
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import socket
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).parent))
from tam_lib import (DIRECTORY_HOSTS, PARKED, SKILL, JsonlCache, fetch, html_to_text, llm_json,  # noqa: E402
                     norm_name, prompt, read_csv, root_domain, write_csv)

log = logging.getLogger("find_domain")
REL_SCHEMA = {"type": "object", "properties": {"answer": {"type": "string", "enum": ["yes", "no", "unsure"]},
                                               "reason": {"type": "string"}}, "required": ["answer", "reason"]}
STOP = {"and", "of", "the", "services", "service", "company", "industries", "enterprises", "international", "usa", "us",
        "holdings", "technologies", "technology", "solutions", "associates", "industrial", "consulting", "group"}


def core_words(name: str) -> list[str]:
    words = norm_name(name).split()
    return [w for w in words if w not in STOP] or words


def evidence(row: dict, text: str) -> str:
    """Deterministic guard after the LLM yes: the page must show where the company is or what it is called."""
    t = text.lower()
    z = (row.get("zip") or "")[:5]
    city = (row.get("city") or "").lower()
    if z and z in t:
        return "zip"
    if city and len(city) > 3 and city in t:
        return "city"
    core = core_words(row.get("company_name") or "")
    if core and (len(core) >= 2 or len(core[0]) >= 6) and all(re.search(rf"\b{re.escape(w)}\b", t) for w in core[:3]):
        return "name"
    return ""


def guesses(name: str) -> list[str]:
    raw = (name or "").lower()
    words = norm_name(name).split()
    if not words:
        return []
    core = core_words(name)
    suffix = next((s for s in ("inc", "llc", "corp", "co") if re.search(rf"\b{s}\b", raw)), "")
    stems = list(dict.fromkeys([
        "".join(words), "".join(core), "-".join(core), "".join(core[:2]), core[0] if len(core[0]) >= 5 else "",
        core[0] + core[-1] if len(core) >= 3 else "", "".join(core) + suffix if suffix else "",
        "".join(w[0] for w in core) + suffix if len(core) >= 2 and suffix else "",
        "".join(w[0] for w in core) if len(core) >= 3 else "",
    ]))
    out = []
    for s in stems:
        if len(s) < 3:
            continue
        for tld in (".com", ".net", ".us", ".co"):
            out.append(s + tld)
    return list(dict.fromkeys(out))[:20]


def resolves(domain: str) -> bool:
    try:
        socket.setdefaulttimeout(2)
        return bool(socket.getaddrinfo(domain, 80))
    except (socket.gaierror, socket.timeout, UnicodeError, OSError):
        return False


_DNS_POOL = ThreadPoolExecutor(64)


def resolving(domains: list[str]) -> list[str]:
    """Resolve all guesses at once (serial lookups made a row take up to 80 s), keep input order."""
    ok = list(_DNS_POOL.map(resolves, domains))
    return [d for d, good in zip(domains, ok) if good]


def clearbit(client: httpx.Client, name: str) -> list[str]:
    """Raw names with suffixes often miss ("BAILEIGH INDUSTRIAL HOLDINGS, LLC" -> []), core names hit (baileigh.com)."""
    out: list[str] = []
    core = core_words(name)
    for q in dict.fromkeys([" ".join(norm_name(name).split()[:3]), " ".join(core[:2])]):
        if not q:
            continue
        try:
            r = client.get("https://autocomplete.clearbit.com/v1/companies/suggest", params={"query": q}, timeout=8)
            out += [x["domain"] for x in (r.json() if r.status_code == 200 else [])[:3] if x.get("domain")]
        except (httpx.HTTPError, json.JSONDecodeError, TypeError):
            continue
    return list(dict.fromkeys(out))[:4]


class Finder:
    def __init__(self, a: argparse.Namespace, prof: dict, cache: JsonlCache):
        self.a, self.prof, self.cache = a, prof, cache
        self.http = httpx.Client(timeout=12, limits=httpx.Limits(max_connections=a.workers * 2))
        self.llm_client = httpx.Client(timeout=90)
        self.lock = threading.Lock()
        self.llm_calls = 0

    def _llm_ok(self) -> bool:
        with self.lock:
            if self.llm_calls >= self.a.max_llm_calls:
                return False
            self.llm_calls += 1
            return True

    def check(self, row: dict, dom: str) -> dict | None:
        final, html, status = fetch(self.http, dom)
        text = html_to_text(html)
        froot = root_domain(final) or dom
        if status != 200 or len(text) < 50 or PARKED.search(text[:3000]) or froot in DIRECTORY_HOSTS:
            return None
        if not self._llm_ok():
            return {"domain": froot, "answer": "unchecked", "reason": "llm cap reached", "homepage_chars": len(text)}
        address = ", ".join(x for x in [row.get("address"), row.get("city"), row.get("state"), row.get("zip")] if x)
        desc = row.get("naics_desc") or row.get("description") or row.get("category") or ""
        src = (row.get("source") or "").split(";")[0]
        kind = self.prof.get("record_kind_by_source", {}).get(src) or self.prof.get("record_kind", "source")
        if row.get("uei") or src == "usaspending":
            p = prompt("domain-relevance", recipient_name=row.get("company_name"), recipient_address=address,
                       award_description=desc, homepage_text=text[:4000])  # verbatim article prompt
        else:
            p = prompt("domain-relevance-generic", record_kind=kind,
                       company_name=row.get("company_name"), address=address, record_description=desc,
                       homepage_text=text[:4000])
        try:
            res = llm_json(p, REL_SCHEMA, name="relevance", max_tokens=200, client=self.llm_client)
        except RuntimeError as e:
            return {"domain": froot, "answer": "error", "reason": str(e)[:200], "homepage_chars": len(text)}
        ans, ev = res.get("answer"), evidence(row, text)
        if ans == "yes" and not ev:
            ans = "unsure"  # the model said yes, but the page shows neither the location nor the full name
        return {"domain": froot, "answer": ans, "reason": res.get("reason"), "evidence": ev,
                "homepage_chars": len(text), "model": res.get("_model")}

    def find(self, row: dict) -> dict:
        try:
            return self._find(row)
        except Exception as e:  # noqa: BLE001 - one bad row must not stop the run
            return {"domain": "", "domain_source": "", "domain_status": f"error: {type(e).__name__}"}

    def _find(self, row: dict) -> dict:
        key = (row.get("uei") or "") + "|" + norm_name(row.get("company_name")) + "|" + (row.get("zip") or "")[:5]
        hit = self.cache.get(key)
        if hit is not None:
            return hit
        tried: list[dict] = []
        given = root_domain(row.get("domain") or row.get("website"))
        if given and not self.a.recheck:
            return self.cache.put(key, {"domain": given, "domain_source": "input", "domain_status": "given"})
        for source, cands in (("input", [given] if given else []),
                              ("clearbit", clearbit(self.http, row.get("company_name") or "")),
                              ("dns_guess", resolving(guesses(row.get("company_name") or "")))):
            for d in cands:
                if any(t["domain"] == d for t in tried) or len([t for t in tried if t.get("answer")]) >= 4:
                    continue
                res = self.check(row, d)
                if res is None:
                    tried.append({"domain": d, "source": source, "answer": None})
                    continue
                tried.append({**res, "source": source})
                if res["answer"] == "yes":
                    return self.cache.put(key, {"domain": res["domain"], "domain_source": source, "domain_status": "verified",
                                                "domain_reason": res["reason"], "domain_evidence": res["evidence"],
                                                "homepage_chars": res["homepage_chars"],
                                                "domain_tried": len(tried)})
        unsure = next((t for t in tried if t.get("answer") == "unsure"), None)
        if unsure:
            return self.cache.put(key, {"domain": unsure["domain"], "domain_source": unsure["source"], "domain_status": "unsure",
                                        "domain_reason": unsure["reason"], "domain_tried": len(tried)})
        return self.cache.put(key, {"domain": "", "domain_source": "", "domain_status": "needs_maps", "domain_tried": len(tried)})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--market", required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--max-llm-calls", type=int, default=2000)
    ap.add_argument("--recheck", action="store_true", help="relevance-check domains that came with the input too")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    prof = json.loads((SKILL / "markets" / f"{a.market}.json").read_text())
    rows = read_csv(a.inp)
    if a.limit:
        rows = rows[:a.limit]
    f = Finder(a, prof, JsonlCache(Path(a.out).parent / "cache" / "domain_find.jsonl"))
    with ThreadPoolExecutor(a.workers) as ex:
        results = list(ex.map(f.find, rows))
    out = [{**r, **{k: v for k, v in res.items() if not k.startswith("_")}} for r, res in zip(rows, results)]
    write_csv(a.out, out)
    stat: dict[str, int] = {}
    for res in results:
        stat[res["domain_status"]] = stat.get(res["domain_status"], 0) + 1
    log.info("%d rows: %s | llm calls %d -> %s", len(out), stat, f.llm_calls, a.out)


if __name__ == "__main__":
    main()
