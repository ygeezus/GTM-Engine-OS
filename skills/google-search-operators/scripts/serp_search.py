#!/usr/bin/env python3
"""Run one Google-operator recipe per CSV row through Serper and write signal columns.

Recipes live in ../recipes.json. One recipe = one question = one query per row.
Google does not reliably honor exclusion operators (-inurl:, inurl:-), so every
recipe filters results in code after the response arrives.

Hard rules in code, not prose:
  - --max-queries caps paid calls (default 50). The run stops at the cap.
  - Every raw response is appended to <out>.raw.jsonl. A re-run resumes from it.
  - An empty result is retried once (Google results change between identical calls).
  - A 429/5xx after 3 tries, or no credit on every key, is an ERROR row, never an abstain.

Usage:
  python3 serp_search.py --recipe ats_roles --csv leads.csv --out out.csv
  python3 serp_search.py --recipe site_keyword --csv leads.csv --var keyword="SOC 2" --out out.csv
  python3 serp_search.py --recipe linkedin_people --csv accts.csv --var titles="VP Sales|Head of Sales" --out out.csv
  python3 serp_search.py --q 'site:jobs.ashbyhq.com/ramp'          # one ad-hoc query, prints JSON
  python3 serp_search.py --balance                                  # credit left on every Serper key
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import json
import logging
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import httpx

SERPER_URL = "https://google.serper.dev/search"
ACCOUNT_URL = "https://google.serper.dev/account"
RECIPES = Path(__file__).resolve().parent.parent / "recipes.json"
REPO_ENV = Path(__file__).resolve().parents[3] / ".env"
KEY_NAMES = ("SERPER_API_KEY", "SERPER_API_KEY_2", "SERPER_API_KEY_3", "SERPER_API_KEY_4", "SERPER_API_KEY_5")
CONCURRENCY = 5  # Serper account rateLimit field = 5

log = logging.getLogger("serp_search")


def load_env_keys() -> dict[str, str]:
    """Serper keys from the environment, then the repo .env. Values never logged."""
    keys: dict[str, str] = {k: os.environ[k] for k in KEY_NAMES if os.environ.get(k)}
    if REPO_ENV.exists():
        for line in REPO_ENV.read_text().splitlines():
            name, _, val = line.partition("=")
            name = name.strip()
            if name in KEY_NAMES and name not in keys and val.strip():
                keys[name] = val.strip().strip("'\"")
    return keys


async def key_balances(client: httpx.AsyncClient, keys: dict[str, str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for name, val in keys.items():
        try:
            r = await client.get(ACCOUNT_URL, headers={"X-API-KEY": val}, timeout=15)
            out[name] = int(r.json().get("balance", 0)) if r.is_success else 0
        except (httpx.HTTPError, ValueError):
            out[name] = 0
    return out


def domain_root(domain: str) -> str:
    host = urlparse(domain if "//" in domain else f"//{domain}").hostname or domain
    host = host.lower().removeprefix("www.")
    return host


def slug_of(domain: str) -> str:
    return domain_root(domain).split(".")[0]


def row_vars(row: dict[str, str], consts: dict[str, str]) -> dict[str, str]:
    """Template variables for one row: CSV columns, then --var constants, then derived."""
    v = {k.strip().lower(): (val or "").strip() for k, val in row.items() if k}
    v.update({k: val for k, val in consts.items() if not v.get(k)})
    if v.get("domain"):
        v["domain"] = domain_root(v["domain"])
        v.setdefault("slug", slug_of(v["domain"]))
        if not v.get("slug"):
            v["slug"] = slug_of(v["domain"])
    if v.get("handle"):
        v["handle"] = v["handle"].lstrip("@").strip("/").split("/")[-1].lower()
    if v.get("titles"):
        v["titles_or"] = " OR ".join(f'"{t.strip()}"' for t in v["titles"].split("|") if t.strip())
    return v


def fill(template: str, v: dict[str, str]) -> str:
    missing = [m for m in re.findall(r"\{(\w+)\}", template) if not v.get(m)]
    if missing:
        raise KeyError(",".join(missing))
    return re.sub(r"\{(\w+)\}", lambda m: v[m.group(1)], template)


def keep(result: dict, filters: dict, v: dict[str, str]) -> bool:
    """Deterministic post-filter. Google ignores parts of the query, so code decides."""
    link = result.get("link", "")
    text = f"{result.get('title', '')} {result.get('snippet', '')}"
    p = urlparse(link)
    host = (p.hostname or "").lower()
    if filters.get("host_is_domain"):
        root = v.get("domain", "")
        if not (host == root or host.endswith("." + root) or host == "www." + root):
            return False
    for bad in filters.get("drop_hosts", []):
        if host.startswith(bad) or f".{bad}" in host:
            return False
    if filters.get("drop_path_prefix"):
        if p.path.lower().startswith(fill(filters["drop_path_prefix"], v).lower()):
            return False
    if filters.get("url_regex"):
        if not re.search(fill(filters["url_regex"], {k: re.escape(x) for k, x in v.items()}), link, re.I):
            return False
    if filters.get("literal"):
        if fill(filters["literal"], v).lower() not in text.lower():
            return False
    return True


class Runner:
    def __init__(self, client: httpx.AsyncClient, keys: dict[str, str], balances: dict[str, int],
                 max_queries: int, raw_path: Path | None, num: int, extra: dict) -> None:
        self.client = client
        self.order = [k for k, b in sorted(balances.items(), key=lambda kv: -kv[1]) if b > 0]
        self.keys = keys
        self.left = max_queries
        self.raw_path = raw_path
        self.num = num
        self.extra = extra
        self.sem = asyncio.Semaphore(CONCURRENCY)
        self.lock = asyncio.Lock()
        self.calls = 0

    async def search(self, q: str) -> dict:
        """One Serper call with key failover and retry. Returns {'organic': [...]} or {'error': ...}."""
        async with self.lock:
            if self.left <= 0:
                return {"error": "max_queries cap reached"}
            self.left -= 1
        async with self.sem:
            for attempt in range(3):
                if not self.order:
                    return {"error": "no Serper key with credit"}
                name = self.order[0]
                try:
                    r = await self.client.post(SERPER_URL, headers={"X-API-KEY": self.keys[name]},
                                               json={"q": q, "num": self.num, **self.extra}, timeout=30)
                except httpx.HTTPError as e:
                    log.warning("http error %s (try %d)", type(e).__name__, attempt + 1)
                    await asyncio.sleep(2 ** attempt)
                    continue
                self.calls += 1
                if r.status_code in (400, 403) and "credit" in r.text.lower():
                    log.warning("%s out of credit, failing over", name)
                    self.order.pop(0)
                    continue
                if r.status_code == 429 or r.status_code >= 500:
                    await asyncio.sleep(2 ** attempt)
                    continue
                if not r.is_success:
                    return {"error": f"http {r.status_code}: {r.text[:200]}"}
                return r.json()
            return {"error": "3 failed tries"}


async def run_rows(args: argparse.Namespace, recipe: dict, consts: dict[str, str]) -> None:
    rows = list(csv.DictReader(open(args.csv, newline="", encoding="utf-8-sig")))
    if args.limit:
        rows = rows[: args.limit]
    out_path = Path(args.out)
    raw_path = out_path.with_suffix(".raw.jsonl")
    done: dict[str, dict] = {}
    if raw_path.exists():
        for line in raw_path.read_text().splitlines():
            rec = json.loads(line)
            if "error" not in rec["response"]:
                done[rec["query"]] = rec["response"]
    log.info("%d rows, %d queries already in %s", len(rows), len(done), raw_path.name)

    keys = load_env_keys()
    async with httpx.AsyncClient() as client:
        balances = await key_balances(client, keys)
        log.info("key balances: %s", balances)
        runner = Runner(client, keys, balances, args.max_queries, raw_path, args.num,
                        {"tbs": args.tbs} if args.tbs else {})
        p = args.recipe

        async def one(i: int, row: dict[str, str]) -> dict[str, str]:
            v = row_vars(row, consts)
            res = {f"{p}_hit": "", f"{p}_count": "0", f"{p}_top_url": "", f"{p}_urls": "",
                   f"{p}_evidence": "", f"{p}_status": "", f"{p}_query": "",
                   f"{p}_needs_judge": "yes" if recipe.get("needs_judge") else ""}
            try:
                q = fill(recipe["query"], v)
            except KeyError as e:
                res[f"{p}_status"] = f"skipped: missing {e.args[0]}"
                return res
            res[f"{p}_query"] = q
            queries = [q] + ([fill(recipe["fallback_query"], v)] if recipe.get("fallback_query") else [])
            kept: list[dict] = []
            status = "empty"
            for qi in queries:
                for attempt in range(2):  # retry an empty response once
                    if qi in done:
                        resp = done[qi]
                    else:
                        resp = await runner.search(qi)
                        with open(raw_path, "a") as f:
                            f.write(json.dumps({"row": i, "query": qi, "response": resp}) + "\n")
                        if "error" not in resp:
                            done[qi] = resp
                    if "error" in resp:
                        status = f"ERROR: {resp['error']}"
                        break
                    organic = resp.get("organic") or []
                    if organic or attempt == 1:
                        kept = [o for o in organic if keep(o, recipe.get("filters", {}), v)]
                        status = "ok"
                        break
                    done.pop(qi, None)
                if kept or status.startswith("ERROR"):
                    break
            res[f"{p}_status"] = status
            res[f"{p}_count"] = str(len(kept))
            if kept:
                res[f"{p}_hit"] = "yes"
                res[f"{p}_top_url"] = kept[0].get("link", "")
                res[f"{p}_urls"] = " | ".join(o.get("link", "") for o in kept[:5])
                res[f"{p}_evidence"] = f"{kept[0].get('title', '')} — {kept[0].get('snippet', '')}"[:400]
            return res

        results = await asyncio.gather(*(one(i, r) for i, r in enumerate(rows)))

    fields = list(rows[0].keys()) + list(results[0].keys()) if rows else []
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, quoting=csv.QUOTE_MINIMAL)
        w.writeheader()
        for row, res in zip(rows, results):
            w.writerow({**row, **res})
    hits = sum(1 for r in results if r[f"{p}_hit"])
    errors = sum(1 for r in results if r[f"{p}_status"].startswith("ERROR"))
    log.info("done: %d rows, %d hits, %d errors, %d paid calls -> %s", len(rows), hits, errors,
             runner.calls, out_path)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--recipe", help="recipe id from recipes.json")
    ap.add_argument("--csv", help="input CSV (columns: domain, company, handle, title, keyword ...)")
    ap.add_argument("--out", help="output CSV; raw responses go to <out>.raw.jsonl")
    ap.add_argument("--var", action="append", default=[], help="campaign constant, key=value (repeatable)")
    ap.add_argument("--max-queries", type=int, default=50, help="hard cap on paid Serper calls (default 50)")
    ap.add_argument("--limit", type=int, default=0, help="only the first N rows (test with 10 first)")
    ap.add_argument("--num", type=int, default=10, help="results per query (10 = 1 credit)")
    ap.add_argument("--tbs", default="", help="time filter, e.g. qdr:w, qdr:m")
    ap.add_argument("--q", help="run one ad-hoc query and print the JSON")
    ap.add_argument("--balance", action="store_true", help="print credit left on every Serper key")
    ap.add_argument("--list", action="store_true", help="list recipes")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)

    recipes = json.loads(RECIPES.read_text())["recipes"]
    if args.list:
        for rid, r in recipes.items():
            sys.stdout.write(f"{rid:24s} {r['question']}\n    {r['query']}\n")
        return
    if args.balance:
        async def bal() -> None:
            async with httpx.AsyncClient() as c:
                sys.stdout.write(json.dumps(await key_balances(c, load_env_keys()), indent=1) + "\n")
        asyncio.run(bal())
        return
    if args.q:
        async def adhoc() -> None:
            keys = load_env_keys()
            async with httpx.AsyncClient() as c:
                r = Runner(c, keys, await key_balances(c, keys), 1, None, args.num,
                           {"tbs": args.tbs} if args.tbs else {})
                sys.stdout.write(json.dumps(await r.search(args.q), indent=1) + "\n")
        asyncio.run(adhoc())
        return
    if not (args.recipe and args.csv and args.out):
        ap.error("--recipe, --csv and --out are required (or use --q / --balance / --list)")
    if args.recipe not in recipes:
        ap.error(f"unknown recipe {args.recipe}; run --list")
    consts = {}
    for kv in args.var:
        k, _, val = kv.partition("=")
        consts[k.strip().lower()] = val.strip()
    asyncio.run(run_rows(args, recipes[args.recipe], consts))


if __name__ == "__main__":
    main()
