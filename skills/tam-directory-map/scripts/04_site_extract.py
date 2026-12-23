"""Pull everything off each website once, so every new company runs through the same flow.

Per domain:
  homepage text (qualify on this), social links (LinkedIn company URL), emails, phones, US addresses,
  founded year from footer/copy, path waterfall for team / careers / locations / contact pages
  (nav links first, then common paths, then /sitemap.xml), open-role count, market tool mentions
  (e.g. SolidWorks on the careers page), Wayback first capture year, company type (prompts/company-type.md),
  and with --names the strict team-page names prompt (prompts/team-names.md).

Free first: plain HTTP. Under 600 homepage characters = the site renders with JavaScript -> js_needed=yes.
Those rows go to the $0 TinyFish/Keenable route through treg, or a paid scraper only after approval.

Usage:
  python3 04_site_extract.py --in out/cad-data/companies_domains.csv --out out/cad-data/companies_sites.csv \
      --market cad-data [--limit 50] [--names] [--workers 16] [--max-llm-calls 4000]
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, urlparse

import httpx

sys.path.insert(0, str(Path(__file__).parent))
from tam_lib import SKILL, JsonlCache, fetch, html_to_text, llm_json, prompt, read_csv, root_domain, write_csv  # noqa: E402

log = logging.getLogger("site_extract")
JS_THRESHOLD = 600
PATHS = {
    "team": ["/team", "/our-team", "/about", "/about-us", "/leadership", "/staff", "/company"],
    "careers": ["/careers", "/jobs", "/join-us", "/employment", "/careers/"],
    "locations": ["/locations", "/our-locations", "/service-areas", "/franchise", "/facilities"],
    "contact": ["/contact", "/contact-us"],
}
NAV_WORDS = {
    "team": r"(team|leadership|about|staff|people|who-we-are)",
    "careers": r"(career|jobs|join|employment|hiring|opportunit)",
    "locations": r"(location|facilit|service-area|franchise|offices)",
    "contact": r"(contact)",
}
EMAIL = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE = re.compile(r"\(?\b\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b")
ADDRESS = re.compile(r"\b\d{1,6}\s+[A-Za-z0-9.\s]{2,40}?\b(?:St|Street|Ave|Avenue|Rd|Road|Blvd|Dr|Drive|Ln|Lane|Way|Pkwy|"
                     r"Parkway|Ct|Court|Hwy|Highway|Pl|Place|Cir|Circle)\b\.?[,\s]+[A-Za-z.\s]{2,30},?\s+[A-Z]{2}\s+\d{5}")
FOUNDED = re.compile(r"(?:since|established|est\.?|founded(?: in)?)\s*(?:in\s*)?((?:19|20)\d{2})", re.I)
COPYRIGHT = re.compile(r"(?:©|\(c\)|copyright)\s*((?:19|20)\d{2})", re.I)
SOCIAL = {"linkedin": r"linkedin\.com/(?:company|school)/[^\"'?#\s<]+", "facebook": r"facebook\.com/[^\"'?#\s<]+",
          "instagram": r"instagram\.com/[^\"'?#\s<]+", "x": r"(?:twitter|x)\.com/[^\"'?#\s<]+",
          "youtube": r"youtube\.com/[^\"'?#\s<]+"}
ROLE_HINT = re.compile(r"\b(apply now|job description|full[- ]time|part[- ]time|position|opening|we're hiring|now hiring)\b", re.I)
TYPE_SCHEMA = {"type": "object", "properties": {"tag": {"type": "string"}, "evidence": {"type": "string"}}, "required": ["tag", "evidence"]}
NAMES_SCHEMA = {"type": "object", "properties": {"people": {"type": "array", "items": {"type": "object", "properties": {
    "full_name": {"type": "string"}, "title": {"type": "string"}}, "required": ["full_name"]}}}, "required": ["people"]}


def links(html: str, base: str) -> list[str]:
    return [urljoin(base, h) for h in re.findall(r"href=[\"']([^\"'#]+)", html or "", re.I)]


_WB_LOCK = threading.Lock()
_WB_LAST = [0.0]
WB_MIN_GAP = 0.4  # seconds between CDX calls (~2.5/s across all threads); the archive throttles bursts


def wayback_first(client: httpx.Client, domain: str) -> str:
    with _WB_LOCK:
        wait = _WB_LAST[0] + WB_MIN_GAP - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _WB_LAST[0] = time.monotonic()
    try:
        r = client.get("https://web.archive.org/cdx/search/cdx",
                       params={"url": domain, "limit": 1, "output": "json", "fl": "timestamp"}, timeout=20)
        d = r.json() if r.status_code == 200 and r.text.strip() else []
        return d[1][0][:4] if len(d) > 1 else ""
    except (httpx.HTTPError, json.JSONDecodeError, IndexError):
        return ""


class Extractor:
    def __init__(self, a: argparse.Namespace, prof: dict, cache: JsonlCache):
        self.a, self.prof, self.cache = a, prof, cache
        self.http = httpx.Client(timeout=12, limits=httpx.Limits(max_connections=a.workers * 3))
        self.llm_client = httpx.Client(timeout=90)
        self.tools = [t for t in prof.get("people_search", {}).get("tools_any", [])]
        self.lock = threading.Lock()
        self.llm_calls = 0

    def _llm_ok(self) -> bool:
        with self.lock:
            if self.llm_calls >= self.a.max_llm_calls:
                return False
            self.llm_calls += 1
            return True

    def page(self, kind: str, base: str, home_html: str) -> tuple[str, str]:
        host = urlparse(base).hostname or ""
        nav = [u for u in links(home_html, base) if (urlparse(u).hostname or "") == host
               and re.search(NAV_WORDS[kind], urlparse(u).path, re.I)]
        for u in list(dict.fromkeys(nav))[:3] + [urljoin(base, p) for p in PATHS[kind]]:
            final, html, status = fetch(self.http, u)
            if status == 200 and html and (urlparse(final).hostname or "") == host and final.rstrip("/") != base.rstrip("/"):
                return final, html
        final, xml, status = fetch(self.http, urljoin(base, "/sitemap.xml"))
        if status == 200 and xml:
            for loc in re.findall(r"<loc>([^<]+)</loc>", xml)[:500]:
                if re.search(NAV_WORDS[kind], urlparse(loc).path, re.I):
                    f2, html, s2 = fetch(self.http, loc)
                    if s2 == 200 and html:
                        return f2, html
        return "", ""

    def extract(self, row: dict) -> dict:
        try:
            return self._extract(row)
        except Exception as e:  # noqa: BLE001 - one bad site must not stop a 14K run
            return {"site_status": f"error: {type(e).__name__}"}

    def _extract(self, row: dict) -> dict:
        dom = root_domain(row.get("domain"))
        if not dom:
            return {"site_status": "no_domain"}
        hit = self.cache.get(dom)
        if hit is not None:
            return hit
        base, home, status = fetch(self.http, dom)
        text = html_to_text(home)
        if status != 200 or not home:
            return self.cache.put(dom, {"site_status": f"http_{status}"})
        out = {"site_status": "ok", "homepage_text": text[:6000], "homepage_chars": len(text),
               "js_needed": "yes" if len(text) < JS_THRESHOLD else "no"}
        for k, pat in SOCIAL.items():
            m = re.search(pat, home, re.I)
            out[f"social_{k}"] = "https://www." + m.group(0).rstrip("/\\") if m else ""
        pages = {"home": (base, home)}
        kinds = ("team", "careers", "locations", "contact")
        with ThreadPoolExecutor(4) as kp:  # the four path waterfalls run side by side
            for kind, res in zip(kinds, kp.map(lambda k: self.page(k, base, home), kinds)):
                pages[kind] = res
                out[f"{kind}_url"] = res[0]
        all_text = {k: html_to_text(h) for k, (_, h) in pages.items()}
        blob_html = " ".join(h for _, h in pages.values())
        emails = sorted({e.lower() for e in EMAIL.findall(blob_html) if root_domain(e) == dom
                         and not e.lower().endswith((".png", ".jpg", ".gif", ".webp"))})
        out["emails"] = ";".join(emails[:20])
        out["phones"] = ";".join(sorted(set(PHONE.findall(" ".join(all_text.values()))))[:5])
        addrs = sorted({re.sub(r"\s+", " ", a).strip() for t in all_text.values() for a in ADDRESS.findall(t)})
        out["addresses"] = " | ".join(addrs[:10])
        out["address_count"] = len(addrs)
        years = [int(y) for y in FOUNDED.findall(" ".join(all_text.values()))]
        cyears = [int(y) for y in COPYRIGHT.findall(all_text["home"])]
        out["founded_site"] = min(years) if years else ""
        out["copyright_min"] = min(cyears) if cyears else ""
        out["wayback_first_year"] = wayback_first(self.http, dom)
        careers = all_text.get("careers", "")
        out["open_roles_hint"] = len(ROLE_HINT.findall(careers))
        tool_hits = {t for t in self.tools if re.search(rf"\b{re.escape(t)}\b", " ".join(all_text.values()), re.I)}
        out["tools_mentioned"] = ";".join(sorted(tool_hits))
        out["hiring_tools"] = ";".join(sorted(t for t in tool_hits if re.search(rf"\b{re.escape(t)}\b", careers, re.I)))
        if len(text) >= 200 and self._llm_ok():
            try:
                res = llm_json(prompt("company-type", homepage_text=text[:4000],
                                      your_tag_list="; ".join(self.prof.get("company_types", []))),
                               TYPE_SCHEMA, name="company_type", max_tokens=250, client=self.llm_client)
                out["company_type"], out["company_type_evidence"] = res.get("tag", ""), res.get("evidence", "")[:300]
            except RuntimeError as e:
                out["company_type"], out["company_type_evidence"] = "", f"error: {str(e)[:150]}"
        team_text = all_text.get("team", "")
        if self.a.names and len(team_text) > 200 and self._llm_ok():
            try:
                res = llm_json(prompt("team-names", page_text=team_text[:8000]), NAMES_SCHEMA, name="team_names",
                               max_tokens=800, client=self.llm_client)
                out["team_names"] = json.dumps(res.get("people", [])[:40], ensure_ascii=False)
            except RuntimeError as e:
                out["team_names"] = f"error: {str(e)[:150]}"
        return self.cache.put(dom, out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--market", required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--names", action="store_true")
    ap.add_argument("--max-llm-calls", type=int, default=4000)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    prof = json.loads((SKILL / "markets" / f"{a.market}.json").read_text())
    rows = [r for r in read_csv(a.inp)]
    if a.limit:
        rows = rows[:a.limit]
    ex = Extractor(a, prof, JsonlCache(Path(a.out).parent / "cache" / "site_extract.jsonl"))
    with ThreadPoolExecutor(a.workers) as pool:
        results = list(pool.map(ex.extract, rows))
    out = [{**r, **{k: v for k, v in res.items() if not k.startswith("_")}} for r, res in zip(rows, results)]
    write_csv(a.out, out)
    js = [r for r in out if r.get("js_needed") == "yes"]
    if js:
        write_csv(Path(a.out).with_name(Path(a.out).stem + "_js_queue.csv"), js, ["company_name", "domain", "homepage_chars"])
    ok = sum(r.get("site_status") == "ok" for r in out)
    log.info("%d rows, %d sites ok, %d need JS route, llm calls %d -> %s", len(out), ok, len(js), ex.llm_calls, a.out)


if __name__ == "__main__":
    main()
