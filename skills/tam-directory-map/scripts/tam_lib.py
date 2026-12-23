"""Shared helpers for the directory-first TAM map: name and domain normalization, dedupe keys, JSONL cache,
.env loading, and a Bedrock JSON call that walks every model and every key (standing rule: never one key).

Method: directory-first market mapping.
"""
from __future__ import annotations

import csv
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import urlparse

import logging

import httpx

logging.getLogger("httpx").setLevel(logging.WARNING)

REPO = Path(__file__).resolve().parents[3]
SKILL = Path(__file__).resolve().parents[1]

SUFFIXES = {
    "inc", "incorporated", "llc", "l l c", "llp", "lp", "ltd", "limited", "corp", "corporation", "co", "company",
    "pc", "pllc", "plc", "gmbh", "sa", "srl", "bv", "pty", "the", "dba", "group", "holdings",
}
MULTI_SUFFIX = re.compile(r"\b(l\s*l\s*c|l\s*l\s*p|p\s*l\s*l\s*c)\b")
FREE_MAIL = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "aol.com", "icloud.com", "msn.com",
             "live.com", "comcast.net", "att.net", "verizon.net", "protonmail.com"}
DIRECTORY_HOSTS = {"linkedin.com", "facebook.com", "yelp.com", "bbb.org", "mapquest.com", "thomasnet.com",
                   "zoominfo.com", "dnb.com", "bizapedia.com", "opencorporates.com", "manta.com", "instagram.com",
                   "twitter.com", "x.com", "youtube.com", "google.com", "sam.gov", "usaspending.gov", "indeed.com",
                   "glassdoor.com", "crunchbase.com", "angi.com", "houzz.com", "buildzoom.com", "wikipedia.org"}


# ---------- normalization ----------

def norm_name(name: str | None) -> str:
    """Lowercase, strip punctuation and legal suffixes. Matching copy only, never for sending."""
    s = (name or "").lower().replace("&", " and ")
    s = MULTI_SUFFIX.sub(" ", s)
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    words = [w for w in s.split() if w]
    while words and words[-1] in SUFFIXES:
        words.pop()
    while words and words[0] == "the":
        words.pop(0)
    return " ".join(words)


def root_domain(url: str | None) -> str:
    """Cut any URL or email to its registrable root (good enough for .com/.net/.us/.co.uk)."""
    u = (url or "").strip().lower()
    if not u:
        return ""
    if "@" in u and "/" not in u:
        u = u.split("@", 1)[1]
    if "://" not in u:
        u = "http://" + u
    host = (urlparse(u).hostname or "").removeprefix("www.")
    parts = host.split(".")
    if len(parts) >= 3 and parts[-2] in {"co", "com", "org", "net", "ac", "gov"} and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def norm_linkedin(url: str | None) -> str:
    m = re.search(r"linkedin\.com/(company|school|showcase)/([^/?#]+)", (url or "").lower())
    return f"linkedin.com/{m.group(1)}/{m.group(2)}" if m else ""


def norm_zip(z: str | None) -> str:
    m = re.match(r"\s*(\d{5})", z or "")
    return m.group(1) if m else (z or "").strip().lower()


def dedupe_keys(row: dict) -> list[str]:
    """Every key that can tie two rows to one company. Order does not matter, union-find merges on any hit."""
    keys = []
    if row.get("uei"):
        keys.append("uei:" + row["uei"].strip().upper())
    d = root_domain(row.get("domain") or row.get("website"))
    if d and d not in FREE_MAIL and d not in DIRECTORY_HOSTS:
        keys.append("dom:" + d)
    li = norm_linkedin(row.get("linkedin_url") or row.get("company_linkedin"))
    if li:
        keys.append("li:" + li)
    if row.get("place_id"):
        keys.append("pid:" + row["place_id"].strip())
    n = norm_name(row.get("company_name") or row.get("name"))
    z = norm_zip(row.get("zip"))
    st = (row.get("state") or "").strip().lower()
    if n and z:
        keys.append(f"nz:{n}|{z}")
    elif n and st and (row.get("city") or "").strip():
        keys.append(f"nc:{n}|{row['city'].strip().lower()}|{st}")
    return keys


# ---------- fetch ----------

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/126.0 Safari/537.36", "Accept-Language": "en-US,en;q=0.9"}
PARKED = re.compile(r"(domain (is|may be) for sale|buy this domain|this domain is parked|parked free|hugedomains|"
                    r"sedo\.com|dan\.com|afternic|godaddy\.com/domainsearch|domain has expired|"
                    r"future home of something|website coming soon|under construction|realnames|get an email address at|personalized email address|index of /)", re.I)


def html_to_text(html: str) -> str:
    html = re.sub(r"(?is)<(script|style|noscript|svg|template)[^>]*>.*?</\1>", " ", html or "")
    html = re.sub(r"(?is)<!--.*?-->", " ", html)
    text = re.sub(r"(?s)<[^>]+>", " ", html)
    text = (text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&#39;", "'").replace("&quot;", '"')
            .replace("&rsquo;", "'").replace("&copy;", "(c)"))
    return re.sub(r"\s+", " ", text).strip()


def fetch(client: httpx.Client, url: str) -> tuple[str, str, int]:
    """GET a page. Returns (final_url, html, status). Never raises; status 0 = network failure."""
    if "://" not in url:
        url = "https://" + url
    for u in (url, url.replace("https://", "http://", 1)):
        try:
            r = client.get(u, headers=UA, follow_redirects=True, timeout=8)
            ctype = r.headers.get("content-type", "")
            if "html" not in ctype and "xml" not in ctype and r.status_code == 200:
                return str(r.url), "", r.status_code
            return str(r.url), r.text[:600_000], r.status_code
        except Exception:  # noqa: BLE001 - InvalidURL, decode, TLS: any bad page is a miss, never a crash
            continue
    return url, "", 0


# ---------- io ----------

def load_env() -> None:
    env = REPO / ".env"
    if not env.exists():
        return
    for line in env.read_text(errors="ignore").splitlines():
        m = re.match(r"^([A-Z0-9_]+)=(.*)$", line.strip())
        if m and m.group(1) not in os.environ:
            os.environ[m.group(1)] = m.group(2).strip().strip('"').strip("'")


def read_csv(path: str | Path) -> list[dict]:
    """UTF-8 first; public rosters are often Windows-1252."""
    csv.field_size_limit(10**9)
    for enc in ("utf-8-sig", "cp1252"):
        try:
            with open(path, newline="", encoding=enc) as f:
                return list(csv.DictReader(f))
        except UnicodeDecodeError:
            continue
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        return list(csv.DictReader(f))


def write_csv(path: str | Path, rows: list[dict], fields: list[str] | None = None) -> None:
    fields = fields or list(dict.fromkeys(k for r in rows for k in r))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    def clean(v):  # page text can carry NUL / control chars the csv module refuses
        return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", v) if isinstance(v, str) else v
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", quoting=csv.QUOTE_MINIMAL)
        w.writeheader()
        w.writerows({k: clean(v) for k, v in r.items()} for r in rows)


class JsonlCache:
    """Append-only cache keyed by a string. Misses are cached too, so no lookup is ever paid for twice."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data: dict[str, dict] = {}
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                try:
                    rec = json.loads(line)
                    self.data[rec["_key"]] = rec
                except (json.JSONDecodeError, KeyError):
                    continue

    def get(self, key: str) -> dict | None:
        return self.data.get(key)

    def put(self, key: str, rec: dict) -> dict:
        rec = {**rec, "_key": key}
        self.data[key] = rec
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec


# ---------- llm ----------

BEDROCK_MODELS = os.environ.get("TAM_LLM_MODELS",
                                "moonshotai.kimi-k2.5,zai.glm-5,openai.gpt-oss-120b-1:0,qwen.qwen3-next-80b-a3b")
TOKEN_PREFIXES = ("BEDROCK_BEARER_TOKEN", "AWS_BEARER_TOKEN_BEDROCK", "BEDROCK_API_KEY")


def bedrock_tokens() -> list[str]:
    load_env()
    seen, out = set(), []
    for k, v in os.environ.items():
        v = (v or "").strip().strip('"')
        if k.startswith(TOKEN_PREFIXES) and v and v not in seen:
            seen.add(v)
            out.append(v)
    return out


def _json_from_text(text: str) -> dict:
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError(f"no JSON in reply: {text[:80]!r}")
    return json.loads(text[start:end + 1])


def llm_json(prompt: str, schema: dict, name: str = "answer", max_tokens: int = 400,
             client: httpx.Client | None = None, region: str = "us-east-1") -> dict:
    """One prompt -> one JSON object, schema forced as a tool call. Walks models x keys before it gives up."""
    tokens = bedrock_tokens()
    if not tokens:
        raise RuntimeError("no Bedrock token in env or .env (BEDROCK_BEARER_TOKEN*)")
    body = {
        "messages": [{"role": "user", "content": [{"text": prompt}]}],
        "inferenceConfig": {"maxTokens": max_tokens, "temperature": 0},
        "toolConfig": {"tools": [{"toolSpec": {"name": name, "description": "Return the answer.",
                                               "inputSchema": {"json": schema}}}],
                       "toolChoice": {"tool": {"name": name}}},
    }
    own = client is None
    client = client or httpx.Client(timeout=90)
    errors = []
    try:
        for model in [m.strip() for m in BEDROCK_MODELS.split(",") if m.strip()]:
            for token in tokens:
                for attempt in range(3):
                    try:
                        url = f"https://bedrock-runtime.{region}.amazonaws.com/model/{model}/converse"
                        hdr = {"Authorization": f"Bearer {token}"}
                        r = client.post(url, headers=hdr, json=body)
                        if r.status_code in (401, 403):
                            raise PermissionError(f"{r.status_code}")
                        if r.status_code == 400 and "toolChoice" in r.text:
                            r = client.post(url, headers=hdr, json={k: v for k, v in body.items() if k != "toolConfig"})
                        r.raise_for_status()
                        content = r.json()["output"]["message"]["content"]
                        for block in content:
                            if "toolUse" in block:
                                return {**block["toolUse"]["input"], "_model": model}
                        return {**_json_from_text("".join(b.get("text", "") for b in content)), "_model": model}
                    except PermissionError as e:
                        errors.append(f"{model}: {e}")
                        break
                    except Exception as e:  # noqa: BLE001 - every failure moves down the chain
                        errors.append(f"{model}: {e}")
                        time.sleep(min(2 ** attempt, 5))
    finally:
        if own:
            client.close()
    raise RuntimeError(" | ".join(errors[-3:]) or "llm request failed")


def prompt(name: str, **values: str) -> str:
    """Load prompts/<name>.md and fill {placeholders}. Prompts are verbatim from the source article."""
    text = (SKILL / "prompts" / f"{name}.md").read_text(encoding="utf-8")
    body = text.split("---PROMPT---", 1)[-1].strip()
    for k, v in values.items():
        body = body.replace("{" + k + "}", str(v or ""))
    return body


# ---------- email patterns ----------

# Common-first order. {f}=first {l}=last {fi}/{li}=initials. 06 guesses in this order when a domain has no data.
EMAIL_PATTERNS = ["{f}", "{f}.{l}", "{f}{l}", "{fi}{l}", "{f}{li}", "{f}_{l}", "{l}", "{fi}.{l}", "{l}{f}",
                  "{l}.{f}", "{f}-{l}", "{l}{fi}", "{fi}{li}", "{l}_{f}", "{f}.{li}", "{fi}_{l}"]
PATTERN_DB = REPO / "tam" / "_shared" / "email_patterns.csv"


def name_part(s: str | None) -> str:
    import unicodedata
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower())


def render_pattern(pat: str, f: str, l: str) -> str:
    return pat.format(f=f, l=l, fi=f[:1], li=l[:1])


def infer_pattern(local: str, f: str, l: str) -> str:
    """Which pattern made this local part from these names. '' when none fits (role inbox, nickname, typo)."""
    if not f or not l:
        return ""
    local = re.sub(r"\d+$", "", (local or "").lower())  # john.smith2 -> john.smith
    for p in EMAIL_PATTERNS:
        if render_pattern(p, f, l) == local:
            return p
    return ""


def greeting(first_name: str | None) -> str:
    """{GREETING} variable. A real person's first name -> "Hey First,". No name -> "Hey there,".
    Rule: never "{Company} team" as a name."""
    f = re.sub(r"[^A-Za-z'\-]", "", (first_name or "").strip())
    if len(f) < 2 or f.lower() in {"info", "sales", "admin", "contact", "office", "team", "hello", "support", "na", "none"}:
        return "Hey there,"
    return f"Hey {f[0].upper() + f[1:].lower() if f.isupper() or f.islower() else f},"
