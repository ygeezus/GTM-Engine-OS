"""site_signals — fetch one homepage and extract what the classifier needs, in code.

Per domain:
  - fetch https://d, https://www.d, http://d (redirects followed, TLS retried once
    without verification on a client that never carries a credential)
  - extract title, meta description, og:site_name, nav items, headings, JSON-LD types,
    generator, script hosts, and body text
  - detect, in code (no LLM): site platform (Shopify, WooCommerce, ...), JS framework,
    cart/checkout signals, parked/for-sale fingerprints, placeholder pages, bot walls,
    DNS death, cross-domain redirects
  - site_status: live | thin | js_rendered | redirected | parked | placeholder | blocked |
    unreachable | dead

Fallbacks (in order, each behind a per-run cap set by the caller). Free first :
  1. html-scraper Worker (CLOUDFLARE_WORKER_URL, free, 100K fetches/day) for thin,
     js_rendered and blocked sites. A fetch from another network gets past some blocks.
  2. Keenable fetch (free 100K requests/month, returns page markdown, renders some JS
     pages). Recovered nytimes.com and marriott.com after the Worker got a 403.
  3. Keenable search (same free credits) for anything still without text, and for
     unreachable and dead sites.
  Paid, opt-in only (caps default 0): Cloudflare Browser Run (paid Cloudflare) and Serper.

Signature lists are code facts, not verdicts on industry. Parked fingerprints come from
the published patterns of Sedo, Bodis, ParkingCrew, Afternic, Dan.com, HugeDomains and
GoDaddy landers, plus marketplace redirect hosts (pingzen.dev parked-domain-detection,
w-shadow.com 2009, NDSS 2015 "Parking Sensors").
"""
from __future__ import annotations

import asyncio
import json
import os
import re
from urllib.parse import urlparse

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/128.0 Safari/537.36")
TEXT_CAP = 4000          # body characters kept per site
HTML_CAP = 600_000       # characters of HTML parsed per page
THIN_TEXT = 250          # below this, the server-rendered page has no usable text

DNS_DEAD = ("nodename nor servname", "name or service not known", "getaddrinfo", "no address associated",
            "nxdomain", "name resolution", "temporary failure in name resolution")

# Marketplace and parking hosts. A redirect to one of these = parked or for sale.
PARK_HOSTS = ("sedo.com", "sedoparking.com", "bodis.com", "parkingcrew.net", "afternic.com", "dan.com",
              "hugedomains.com", "buydomains.com", "undeveloped.com", "atom.com", "squadhelp.com",
              "brandbucket.com", "domainmarket.com", "above.com", "uniregistry.com", "efty.com",
              "domainnamesales.com", "sav.com", "spaceship.com", "porkbun.com", "namecheap.com",
              "godaddy.com", "parked.com", "domainlore.uk", "epik.com", "dynadot.com")
PARK_PHRASES = (
    "this domain is for sale", "this domain may be for sale", "domain is for sale", "buy this domain",
    "the domain name is for sale", "make an offer on this domain", "inquire about this domain",
    "this domain name is available", "get this domain", "domain parking", "parked free", "parked domain",
    "this web page is parked", "this domain has been registered", "is available for purchase",
    "related searches", "sponsored listings", "hugedomains.com", "sedo domain parking", "bodis.com",
    "parkingcrew", "afternic", "this premium domain", "purchase this domain", "the owner of this domain",
)
PLACEHOLDER_PHRASES = (
    "coming soon", "under construction", "website coming soon", "site is under maintenance",
    "account suspended", "this account has been suspended", "default web site page", "welcome to nginx",
    "it works!", "apache2 ubuntu default page", "index of /", "future home of", "launching soon",
    "website is under construction", "web hosting by", "this site can't be reached", "hello world!",
    "plesk", "cpanel, inc", "domain default page", "nothing here yet",
)
# Visible-text phrases of challenge pages. Checked on title + text only, so a normal
# site that loads a reCAPTCHA script is never "blocked".
BOT_WALL = ("just a moment...", "attention required! | cloudflare", "checking your browser",
            "access denied", "request unsuccessful. incapsula", "ddos protection by",
            "verify you are human", "pardon our interruption", "are you a robot")
# HTML markers of a challenge page. Checked only when the page has almost no text.
BOT_WALL_HTML = ("cf-browser-verification", "cf-chl-", "/cdn-cgi/challenge-platform", "_incapsula_resource",
                 "perimeterx", "px-captcha", "datadome")

# (label, regex over lowercased HTML + header blob). Order = priority for the platform column.
PLATFORMS = (
    ("shopify", r"cdn\.shopify\.com|shopify\.theme|myshopify\.com|x-shopid|shopify-digital-wallet"),
    ("woocommerce", r"woocommerce|wc-ajax|wp-content/plugins/woocommerce|wc-block"),
    ("magento", r"mage/cookies|magento|/static/version\d+|mage-init"),
    ("bigcommerce", r"cdn\d*\.bigcommerce\.com|bigcommerce"),
    ("salesforce_commerce", r"demandware|/on/demandware\.store|dwanalytics"),
    ("prestashop", r"prestashop"),
    ("opencart", r"catalog/view/theme|route=product|opencart"),
    ("ecwid", r"ecwid\.com|app\.ecwid"),
    ("shopware", r"shopware"),
    ("wix", r"static\.wixstatic\.com|wix\.com|x-wix-request-id"),
    ("squarespace", r"static1\.squarespace\.com|squarespace"),
    ("square_online", r"square\.site|squareup\.com/online|weebly\.com"),
    ("webflow", r"data-wf-site|webflow\.js|assets\.website-files\.com"),
    ("hubspot_cms", r"hs-scripts\.com|hubspot\.net/hub|hs-sites"),
    ("wordpress", r"wp-content|wp-includes|generator\" content=\"wordpress"),
    ("drupal", r"drupal|sites/default/files"),
    ("framer", r"framerusercontent\.com|framer\.com/m/"),
    ("godaddy_builder", r"img1\.wsimg\.com|godaddy website builder"),
)
COMMERCE_PLATFORMS = frozenset({"shopify", "woocommerce", "magento", "bigcommerce", "salesforce_commerce",
                                "prestashop", "opencart", "ecwid", "shopware"})
FRAMEWORKS = (
    ("nextjs", r"__next_data__|/_next/static"),
    ("nuxt", r"__nuxt|/_nuxt/"),
    ("gatsby", r"___gatsby"),
    ("angular", r"ng-version=|ng-app"),
    ("react_spa", r"<div id=\"root\"></div>|<div id=\"app\"></div>|data-reactroot"),
    ("vue_spa", r"<div id=\"app\"></div>|data-v-app"),
    ("svelte", r"__sveltekit|svelte-"),
)
CART_WORDS = ("add to cart", "add to bag", "add to basket", "shopping cart", "view cart", "checkout", "shop now",
              "buy now", "free shipping", "in stock", "out of stock", "/cart", "/checkout", "/products/",
              "/collections/", "/shop")


def norm_domain(v: str) -> str:
    v = (v or "").strip().lower()
    if not v:
        return ""
    if "@" in v and "/" not in v:
        v = v.split("@", 1)[1]
    if "://" not in v:
        v = "http://" + v
    try:
        host = (urlparse(v).netloc or "").split(":")[0].strip(".")
    except ValueError:
        return ""
    if host.startswith("www."):
        host = host[4:]
    return host if "." in host else ""


def root_of(host: str) -> str:
    labels = host.split(".")
    two_part = len(labels) >= 3 and len(labels[-1]) == 2 and labels[-2] in (
        "co", "com", "org", "net", "ac", "gov", "edu", "ltd", "plc")
    return ".".join(labels[-3:] if two_part else labels[-2:])


def _hits(blob: str, phrases: tuple[str, ...]) -> list[str]:
    return [p for p in phrases if p in blob]


def extract(html: str) -> dict:
    """Structured fields from one HTML page. Script and style text never reach the text."""
    from selectolax.parser import HTMLParser

    tree = HTMLParser(html[:HTML_CAP] or "")
    out: dict = {"title": "", "meta_description": "", "og_site_name": "", "og_type": "", "generator": "",
                 "nav": [], "headings": [], "schema_types": [], "script_hosts": [], "lang": ""}
    t = tree.css_first("title")
    if t:
        out["title"] = re.sub(r"\s+", " ", t.text() or "").strip()[:200]
    for m in tree.css("meta"):
        a = m.attributes
        name = (a.get("name") or a.get("property") or "").lower()
        content = (a.get("content") or "").strip()
        if not content:
            continue
        if name in ("description", "og:description") and not out["meta_description"]:
            out["meta_description"] = content[:400]
        elif name == "og:site_name":
            out["og_site_name"] = content[:120]
        elif name == "og:type":
            out["og_type"] = content[:40]
        elif name == "generator":
            out["generator"] = content[:80]
    h = tree.css_first("html")
    if h:
        out["lang"] = (h.attributes.get("lang") or "")[:10]
    types: list[str] = []
    for s in tree.css('script[type="application/ld+json"]'):
        for m in re.findall(r'"@type"\s*:\s*"([^"]+)"', s.text() or ""):
            if m not in types:
                types.append(m)
    out["schema_types"] = types[:15]
    hosts: list[str] = []
    for s in tree.css("script[src]"):
        hst = norm_domain(s.attributes.get("src") or "")
        if hst and hst not in hosts:
            hosts.append(hst)
    out["script_hosts"] = hosts[:25]
    nav: list[str] = []
    for a in tree.css("nav a, header a"):
        txt = re.sub(r"\s+", " ", a.text() or "").strip()
        if 1 < len(txt) <= 40 and txt not in nav:
            nav.append(txt)
    out["nav"] = nav[:40]
    # Asset blob for platform detection: URLs, inline scripts, generator, ids and classes.
    # Visible text is NOT in it, so "we integrate with WooCommerce" is not a platform hit.
    assets: list[str] = [out["generator"]]
    for node in tree.css("script, link, img, form, body, html, div[id]"):
        a = node.attributes
        assets += [a.get("src") or "", a.get("href") or "", a.get("action") or "", a.get("id") or "",
                   a.get("class") or ""]
        if node.tag == "script" and not a.get("src"):
            assets.append((node.text() or "")[:3000])
    hrefs = [(x.attributes.get("href") or "") for x in tree.css("a[href]")]
    out["_assets"] = " ".join(assets)[:300_000]
    out["_hrefs"] = " ".join(hrefs)[:100_000]
    heads: list[str] = []
    for hh in tree.css("h1, h2"):
        txt = re.sub(r"\s+", " ", hh.text() or "").strip()
        if 2 < len(txt) <= 160 and txt not in heads:
            heads.append(txt)
    out["headings"] = heads[:12]
    for tag in tree.css("script,style,noscript,svg,template,iframe"):
        tag.decompose()
    root = tree.body or tree.root
    lines, seen = [], set()
    for ln in (root.text(separator="\n") if root else "").splitlines():
        ln = re.sub(r"\s+", " ", ln).strip()
        if len(ln) > 1 and ln.lower() not in seen:
            seen.add(ln.lower())
            lines.append(ln)
    out["text"] = "\n".join(lines)[:TEXT_CAP]
    out["text_chars"] = len("\n".join(lines))
    return out


def detect(html: str, headers: dict, fields: dict) -> dict:
    """Code facts about the site. No industry judgment here."""
    assets = (fields.pop("_assets", "") + " " + json.dumps(headers)).lower()
    hrefs = fields.pop("_hrefs", "").lower()
    text = (fields.get("title", "") + "\n" + fields.get("text", "")).lower()
    platforms = [name for name, rx in PLATFORMS if re.search(rx, assets)]
    # Frameworks leave markers in the raw shell (empty root divs), so they read the HTML head.
    frameworks = [name for name, rx in FRAMEWORKS if re.search(rx, html[:HTML_CAP].lower())]
    cart = [w for w in CART_WORDS if (w in hrefs if w.startswith("/") else w in text)]
    # Offer alone is a SaaS pricing card. A product store marks up Product.
    product_schema = any(t.lower() in ("product", "productgroup") for t in fields.get("schema_types", []))
    commerce = [p for p in platforms if p in COMMERCE_PLATFORMS]
    if commerce:
        ecom = "strong"
    elif (product_schema and cart) or len(cart) >= 3:
        ecom = "weak"
    else:
        ecom = "none"
    return {"platforms": platforms, "frameworks": frameworks, "cart_signals": cart[:8],
            "product_schema": product_schema, "ecommerce_signal": ecom,
            "park_hits": _hits(text, PARK_PHRASES), "placeholder_hits": _hits(text, PLACEHOLDER_PHRASES),
            "bot_wall_hits": _hits(text[:2000], BOT_WALL)
            + (_hits(html[:50000].lower(), BOT_WALL_HTML) if fields.get("text_chars", 0) < 1500 else [])}


_INSECURE = None


def _insecure_client():
    """Unverified-TLS client for public page reads only. Never send credentials on it."""
    global _INSECURE
    if _INSECURE is None:
        import httpx
        _INSECURE = httpx.AsyncClient(headers={"User-Agent": UA}, verify=False, timeout=20.0)
    return _INSECURE


async def _get(client, url: str) -> dict:
    try:
        try:
            r = await client.get(url, follow_redirects=True)
        except Exception as e:  # noqa: BLE001
            if "SSL" not in type(e).__name__ and "CERTIFICATE" not in str(e).upper():
                raise
            r = await _insecure_client().get(url, follow_redirects=True)
        ctype = r.headers.get("content-type", "")
        html = r.text if ("html" in ctype or not ctype) else ""
        keep = {k: v for k, v in r.headers.items() if k.lower() in (
            "server", "x-powered-by", "x-shopid", "x-wix-request-id", "cf-mitigated", "x-generator")}
        return {"ok": r.is_success, "status": r.status_code, "final_url": str(r.url), "html": html,
                "headers": keep, "error": ""}
    except Exception as e:  # noqa: BLE001 - every fetch error is recorded, not raised
        return {"ok": False, "status": 0, "final_url": url, "html": "", "headers": {},
                "error": f"{type(e).__name__}: {str(e)[:160]}"}


def classify_status(domain: str, res: dict, fields: dict, sig: dict) -> str:
    final = norm_domain(res.get("final_url", ""))
    err = (res.get("error") or "").lower()
    if res.get("status", 0) == 0 and any(s in err for s in DNS_DEAD):
        return "dead"
    if final and any(final == h or final.endswith("." + h) for h in PARK_HOSTS) and root_of(final) != root_of(domain):
        return "parked"
    if sig.get("park_hits") and fields.get("text_chars", 0) < 3000:
        return "parked"
    if sig.get("bot_wall_hits") or res.get("status") in (401, 403, 429) or (res.get("headers") or {}).get("cf-mitigated"):
        return "blocked"
    if res.get("status", 0) == 0 or res.get("status", 0) >= 500:
        return "unreachable"
    if res.get("status", 0) >= 400:
        return "blocked"
    if sig.get("placeholder_hits") and fields.get("text_chars", 0) < 1200:
        return "placeholder"
    if fields.get("text_chars", 0) < THIN_TEXT:
        return "js_rendered" if sig.get("frameworks") or sig.get("platforms") else "thin"
    if final and root_of(final) != root_of(domain):
        return "redirected"
    return "live"


async def fetch_site(client, domain: str) -> dict:
    """One homepage record. Never raises."""
    res: dict = {}
    for cand in (f"https://{domain}", f"https://www.{domain}", f"http://{domain}"):
        res = await _get(client, cand)
        if res["ok"] and res["html"]:
            break
        if res.get("status", 0) == 0 and any(s in (res.get("error") or "").lower() for s in DNS_DEAD) \
                and cand.startswith("https://www."):
            break  # apex and www both fail DNS: the http:// retry cannot help
    fields = extract(res.get("html", "")) if res.get("html") else {"text": "", "text_chars": 0}
    sig = detect(res.get("html", ""), res.get("headers", {}), fields)
    status = classify_status(domain, res, fields, sig)
    return {"domain": domain, "status_code": res.get("status", 0), "final_url": res.get("final_url", ""),
            "final_domain": norm_domain(res.get("final_url", "")), "error": res.get("error", ""),
            "headers": res.get("headers", {}), "fields": fields, "signals": sig, "site_status": status,
            "fallbacks": {}}


# ── fallbacks ─────────────────────────────────────────────────────────────────
class Budget:
    """Per-run spend cap for one paid fallback. The cap lives in code, not in a prompt."""

    def __init__(self, name: str, cap: int):
        self.name, self.cap, self.used, self.disabled = name, cap, 0, ""
        self.lock = asyncio.Lock()

    async def take(self) -> bool:
        async with self.lock:
            if self.disabled or self.used >= self.cap:
                return False
            self.used += 1
            return True


def _env(key: str) -> str:
    return os.environ.get(key, "")


async def worker_fetch(client, domain: str, budget: Budget) -> dict | None:
    """Free html-scraper Worker. Returns a fetch result shaped like _get(), or None."""
    url, key = _env("CLOUDFLARE_WORKER_URL"), _env("CLOUDFLARE_WORKER_KEY")
    if not url or not key:
        budget.disabled = budget.disabled or "no CLOUDFLARE_WORKER_URL / CLOUDFLARE_WORKER_KEY"
        return None
    if not await budget.take():
        return None
    try:
        r = await client.get(url, params={"url": f"https://{domain}"}, headers={"X-Auth": key}, timeout=45.0)
        d = r.json()
    except Exception:  # noqa: BLE001
        return None
    if not (d.get("ok") and d.get("html")):
        return None
    return {"ok": True, "status": d.get("status") or 200, "final_url": d.get("final_url") or f"https://{domain}",
            "html": d["html"], "headers": {}, "error": ""}


async def keenable_fetch(client, domain: str, budget: Budget) -> str:
    key = _env("KEENABLE_API_KEY")
    if not key:
        budget.disabled = budget.disabled or "no KEENABLE_API_KEY"
        return ""
    if not await budget.take():
        return ""
    try:
        r = await client.get("https://api.keenable.ai/v1/fetch", params={"url": f"https://{domain}"},
                             headers={"X-API-Key": key}, timeout=60.0)
    except Exception:  # noqa: BLE001
        return ""
    if r.status_code == 402:
        budget.disabled = "Keenable: monthly credits spent (HTTP 402)"
        return ""
    if not r.is_success:
        return ""
    d = r.json()
    if d.get("error"):
        return ""
    head = "\n".join(x for x in (d.get("title") or "", d.get("description") or "") if x)
    return (head + "\n" + (d.get("content") or "")).strip()[:TEXT_CAP]


async def keenable_search(client, domain: str, budget: Budget) -> list[dict]:
    key = _env("KEENABLE_API_KEY")
    if not key:
        budget.disabled = budget.disabled or "no KEENABLE_API_KEY"
        return []
    if not await budget.take():
        return []
    try:
        r = await client.post("https://api.keenable.ai/v1/search", headers={"X-API-Key": key},
                              json={"query": domain, "max_results": 5}, timeout=60.0)
    except Exception:  # noqa: BLE001
        return []
    if r.status_code == 402:
        budget.disabled = "Keenable: monthly credits spent (HTTP 402)"
        return []
    if not r.is_success:
        return []
    root = root_of(domain)
    out = []
    for o in (r.json().get("results") or []):
        host = norm_domain(o.get("url", ""))
        out.append({"title": (o.get("title") or "")[:160],
                    "snippet": re.sub(r"\s+", " ", o.get("snippet") or o.get("description") or "")[:300],
                    "link": o.get("url", ""), "same_site": bool(host) and root_of(host) == root})
    out.sort(key=lambda x: not x["same_site"])  # same-site results describe this domain, not a namesake
    return out[:5]


async def browser_run_markdown(client, url: str, budget: Budget) -> str:
    """PAID Cloudflare Browser Run. Opt-in only (--max-browser-run, default 0)."""
    acct, tok = _env("CLOUDFLARE_ACCOUNT_ID"), _env("CLOUDFLARE_API_TOKEN")
    if not acct or not tok:
        budget.disabled = budget.disabled or "no CLOUDFLARE_ACCOUNT_ID / CLOUDFLARE_API_TOKEN"
        return ""
    if not await budget.take():
        return ""
    for attempt in range(3):
        try:
            r = await client.post(
                f"https://api.cloudflare.com/client/v4/accounts/{acct}/browser-rendering/markdown",
                headers={"Authorization": f"Bearer {tok}"},
                json={"url": url, "gotoOptions": {"waitUntil": "networkidle2", "timeout": 30000}}, timeout=60.0)
            if r.status_code == 429:
                await asyncio.sleep(3 * (attempt + 1))
                continue
            d = r.json()
            return (d.get("result") or "")[:TEXT_CAP] if d.get("success") else ""
        except Exception:  # noqa: BLE001
            await asyncio.sleep(2)
    return ""


async def serper_search(client, domain: str, budget: Budget) -> list[dict]:
    """PAID Serper credits. Opt-in only (--max-serper, default 0)."""
    key = _env("SERPER_API_KEY")
    if not key:
        budget.disabled = budget.disabled or "no SERPER_API_KEY"
        return []
    if not await budget.take():
        return []
    try:
        r = await client.post("https://google.serper.dev/search", headers={"X-API-KEY": key},
                              json={"q": domain, "num": 5}, timeout=20.0)
    except Exception:  # noqa: BLE001
        return []
    if r.status_code == 400 and "credit" in r.text.lower():
        budget.disabled = "Serper: not enough credits"
        return []
    if not r.is_success:
        return []
    root = root_of(domain)
    out = []
    for o in (r.json().get("organic") or []):
        host = norm_domain(o.get("link", ""))
        out.append({"title": o.get("title", "")[:160], "snippet": (o.get("snippet") or "")[:300],
                    "link": o.get("link", ""), "same_site": bool(host) and root_of(host) == root})
    out.sort(key=lambda x: not x["same_site"])
    return out[:5]


TEXT_STATUSES = ("thin", "js_rendered", "blocked")          # a fetch from elsewhere may get the page
SEARCH_STATUSES = ("blocked", "unreachable", "dead", "thin", "js_rendered")
BUDGET_NAMES = ("worker", "keenable", "browser_run", "serper")


def _usable(text: str) -> bool:
    return len(text or "") >= THIN_TEXT


async def apply_fallbacks(client, rec: dict, budgets: dict) -> dict:
    """Free lanes first, paid lanes only when their cap is above 0. Never raises."""
    d = rec["domain"]
    if rec["site_status"] in TEXT_STATUSES:
        res = await worker_fetch(client, d, budgets["worker"])
        if res:
            fields = extract(res["html"])
            sig = detect(res["html"], res["headers"], fields)
            st = classify_status(d, res, fields, sig)
            if st not in TEXT_STATUSES:  # the Worker got the real page: it replaces the direct fetch
                rec.update({"status_code": res["status"], "final_url": res["final_url"],
                            "final_domain": norm_domain(res["final_url"]), "fields": fields, "signals": sig,
                            "site_status": st})
                rec["fallbacks"]["worker"] = True
    if rec["site_status"] in TEXT_STATUSES:
        for name, fn in (("keenable_fetch", keenable_fetch), ("browser_run", None)):
            if name == "browser_run":
                md = await browser_run_markdown(client, f"https://{d}", budgets["browser_run"])
            else:
                md = await fn(client, d, budgets["keenable"])
            if not _usable(md):
                continue
            low = md.lower()
            if _hits(low, BOT_WALL):
                continue
            rec["fallbacks"]["page_text"] = md
            rec["fallbacks"]["page_text_source"] = name
            if _hits(low, PARK_PHRASES) and len(md) < 3000:
                rec["site_status"] = "parked"
            break
    if rec["site_status"] in SEARCH_STATUSES and "page_text" not in rec["fallbacks"]:
        hits = await keenable_search(client, d, budgets["keenable"])
        if not hits:
            hits = await serper_search(client, d, budgets["serper"])
        if hits:
            rec["fallbacks"]["serp"] = hits
    return rec
