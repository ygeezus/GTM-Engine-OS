#!/usr/bin/env python3
"""Offline checks for site_signals: parked, placeholder, bot wall, platform, JS shell,
DNS death and redirect. No network. Run: python3 evals/test_signals.py"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import site_signals as ss  # noqa: E402

LONG = "<p>" + "We build custom steel staircases for homes and offices in Ohio. " * 20 + "</p>"
CASES = [
    ("parked phrase", "acme.com", {"ok": True, "status": 200, "final_url": "https://acme.com/",
     "html": "<title>acme.com</title><body>This domain is for sale! Make an offer on this domain. Related searches</body>"},
     "parked"),
    ("marketplace redirect", "acme.com", {"ok": True, "status": 200, "final_url": "https://www.hugedomains.com/domain_profile.cfm?d=acme.com",
     "html": "<title>Acme.com is for sale</title><body>" + "Premium names. " * 40 + "</body>"}, "parked"),
    ("placeholder", "acme.com", {"ok": True, "status": 200, "final_url": "https://acme.com/",
     "html": "<title>Coming soon</title><body>Website coming soon. Stay tuned.</body>"}, "placeholder"),
    ("bot wall", "acme.com", {"ok": False, "status": 403, "final_url": "https://acme.com/",
     "html": "<title>Just a moment...</title><body>Checking your browser</body>"}, "blocked"),
    ("dns dead", "acme.com", {"ok": False, "status": 0, "final_url": "https://acme.com", "html": "",
     "error": "ConnectError: [Errno 8] nodename nor servname provided, or not known"}, "dead"),
    ("server error", "acme.com", {"ok": False, "status": 502, "final_url": "https://acme.com", "html": "<body>Bad gateway</body>"},
     "unreachable"),
    ("js shell", "acme.com", {"ok": True, "status": 200, "final_url": "https://acme.com/",
     "html": '<title>Acme</title><body><div id="__next"></div><script src="/_next/static/x.js"></script></body>'}, "js_rendered"),
    ("thin", "acme.com", {"ok": True, "status": 200, "final_url": "https://acme.com/", "html": "<title>Acme</title><body>Hi</body>"},
     "thin"),
    ("redirect elsewhere", "acme.com", {"ok": True, "status": 200, "final_url": "https://newbrand.io/", "html": LONG}, "redirected"),
    ("live", "acme.com", {"ok": True, "status": 200, "final_url": "https://www.acme.com/", "html": LONG}, "live"),
    ("live co.uk subdomain", "acme.co.uk", {"ok": True, "status": 200, "final_url": "https://shop.acme.co.uk/", "html": LONG},
     "live"),
]
SHOP = ('<html><head><script src="https://cdn.shopify.com/s/x.js"></script>'
        '<script type="application/ld+json">{"@type":"Product"}</script></head>'
        '<body><a href="/cart">Cart</a> Add to cart' + LONG + "</body></html>")


def main() -> int:
    bad = 0
    for name, domain, res, want in CASES:
        res.setdefault("headers", {})
        res.setdefault("error", "")
        f = ss.extract(res["html"]) if res["html"] else {"text": "", "text_chars": 0}
        sig = ss.detect(res["html"], res["headers"], f)
        got = ss.classify_status(domain, res, f, sig)
        ok = got == want
        bad += not ok
        print(f"{'PASS' if ok else 'FAIL'} {name}: {got} (want {want})")
    f = ss.extract(SHOP)
    sig = ss.detect(SHOP, {}, f)
    ok = sig["platforms"][:1] == ["shopify"] and sig["ecommerce_signal"] == "strong" and sig["product_schema"]
    bad += not ok
    print(f"{'PASS' if ok else 'FAIL'} shopify store: platforms={sig['platforms']} ecommerce={sig['ecommerce_signal']}")
    f = ss.extract(LONG)
    sig = ss.detect(LONG, {}, f)
    ok = sig["ecommerce_signal"] == "none" and not sig["platforms"]
    bad += not ok
    print(f"{'PASS' if ok else 'FAIL'} plain services site: ecommerce={sig['ecommerce_signal']}")
    print(f"\n{len(CASES) + 2 - bad}/{len(CASES) + 2} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
