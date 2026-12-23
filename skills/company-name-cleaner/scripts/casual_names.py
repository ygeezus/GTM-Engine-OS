#!/usr/bin/env python3
"""Clean company names into their spoken form: one LLM call per name, then code guards.
Guards: placeholder block list, and every word in the answer must come from the name or the domain.
Uses AWS Bedrock, tries each model and key in turn, resumes from --cache.
  python3 casual_names.py --input in.csv --output out.csv --name-col company --domain-col domain --about-col about --cache c.jsonl [--sample 40]"""
from __future__ import annotations
import argparse, asyncio, csv, json, os, re, sys, unicodedata
from pathlib import Path
import httpx
csv.field_size_limit(sys.maxsize)
MODELS = ["moonshotai.kimi-k2.5", "zai.glm-5"]
_ROOT = Path(__file__).resolve().parents[3]
def cold_prompt():
    """Load the prompt."""
    return (Path(__file__).resolve().parents[1] / "prompts/company_name_v2.md").read_text().strip()
TOKEN_PREFIXES = ("BEDROCK_BEARER_TOKEN", "AWS_BEARER_TOKEN_BEDROCK", "BEDROCK_API_KEY")
REGION = os.environ.get("BEDROCK_AWS_REGION") or os.environ.get("AWS_BEDROCK_REGION") or "us-east-1"
BLOCK = {"na", "n", "none", "null", "nil", "unknown", "unknowncompany", "tbd", "tba", "test", "testing", "xxx", "asdf", "retired", "unemployed", "student",
         "freelance", "freelancer", "selfemployed", "self", "soleproprietor", "privatepractice", "private", "confidential", "stealth", "stealthmode", "other", "various"}
norm = lambda s: re.sub(r"[^a-z0-9à-ÿ]", "", (s or "").lower())
def env_tokens():
    env = {}
    for p in (Path(__file__).resolve().parents[3] / ".env",):
        if p.exists():
            for l in p.read_text().splitlines():
                if "=" in l and not l.startswith("#"): k, v = l.split("=", 1); env[k] = v
    env.update(os.environ); seen, out = set(), []
    for k, v in env.items():
        v = (v or "").strip().strip('"')
        if k.startswith(TOKEN_PREFIXES) and v and v not in seen: seen.add(v); out.append(v)
    return out
import unicodedata
def _ascii(x: str) -> str: return "".join(ch for ch in unicodedata.normalize("NFKD", x) if not unicodedata.combining(ch))
def guard(out: str, name: str, domain: str):
    """Block placeholders and any answer that uses a word missing from the name and domain."""
    out = (out or "").strip().strip('"').strip("`").splitlines()[0].strip() if (out or "").strip() else ""
    out = re.sub(r"[\u2013\u2014]", "-", out).strip(" .,;:'\"")
    if not norm(name) or norm(name) in BLOCK or norm(name).startswith("selfemployed"): return "", "placeholder"
    if not out or len(out) > 40 or norm(out) in BLOCK: return "", "guard_failed"
    if _ascii(name) == name and _ascii(domain) == domain: out = _ascii(out)          # the model may add a real accent (Cotelac -> Cotelac); never invent one
    pool = norm(name) + norm(domain)
    if not all(norm(w) in pool for w in re.split(r"[\s/&]+", out) if norm(w)): return "", "guard_failed"
    return out, "ok"
async def ask(c, tokens, user, system=""):
    last = None
    for m in MODELS:
        for t in tokens:
            for a in range(3):
                try:
                    r = await c.post(f"https://bedrock-runtime.{REGION}.amazonaws.com/model/{m}/converse", headers={"Authorization": f"Bearer {t}"}, timeout=90,
                        json={**({"system": [{"text": system}]} if system else {}), "messages": [{"role": "user", "content": [{"text": user}]}], "inferenceConfig": {"maxTokens": 120, "temperature": 0}})
                    if r.status_code in (429, 500, 502, 503, 529): await asyncio.sleep(2 * 2 ** a); continue
                    r.raise_for_status(); return "".join(b.get("text", "") for b in r.json()["output"]["message"]["content"]), m
                except Exception as e: last = e
    raise RuntimeError(str(last)[:80])
async def run(rows, a):
    tokens = env_tokens(); cache = {}; COLD = cold_prompt()
    cp = Path(a.cache) if a.cache else None
    if cp and cp.exists():
        for l in cp.read_text().splitlines():
            if l.strip(): j = json.loads(l); cache[j["k"]] = j
    sem = asyncio.Semaphore(a.concurrency)
    async with httpx.AsyncClient() as c:
        async def one(r):
            name, dom = r.get(a.name_col, ""), (r.get(a.domain_col, "") or "").lower().replace("www.", "")
            about = (r.get(a.about_col, "") if a.about_col else "")[:500]
            ev = " ".join(r.get(k, "") for k in a.evidence_cols.split(",") if k) + " " + about
            key = f"{name}|{dom}"
            if key in cache: j = cache[key]
            else:
                async with sem:
                    try:
                        if not norm(name) or norm(name) in BLOCK or norm(name).startswith("selfemployed"): j = {"k": key, "name": "", "status": "placeholder", "model": "", "step1": "", "step2": ""}
                        else:
                            t2, m = await ask(c, tokens, f'name="{name}" domain="{dom}" about="{about[:300].replace(chr(34), chr(39))}"\nApply rule 10: a brand word in capitals gets Title Case unless it is a 2 to 4 letter initialism or has no vowels.', COLD)   # ONE call
                            try: t2 = json.loads(t2[t2.find("{"): t2.rfind("}") + 1]).get("company_clean", "")
                            except Exception: t2 = ""
                            c2, st2 = guard(t2, name, dom)                                                                   # guards only: words must come from the name or domain
                            j = {"k": key, "name": c2 if st2 == "ok" else name, "status": st2, "model": m, "step1": "", "step2": c2}
                    except Exception as e: j = {"k": key, "name": "", "status": "error", "model": "", "step1": "", "step2": str(e)[:60]}
                if cp: open(cp, "a").write(json.dumps(j, ensure_ascii=False) + "\n")
            r["casual_name"], r["casual_status"], r["casual_model"], r["model_clean"] = j["name"], j["status"], j["model"], j.get("step2", "")
        await asyncio.gather(*[one(r) for r in rows])
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--input", required=True); ap.add_argument("--output", required=True)
    ap.add_argument("--name-col", default="company_name"); ap.add_argument("--domain-col", default="domain"); ap.add_argument("--about-col", default="")
    ap.add_argument("--evidence-cols", default=""); ap.add_argument("--sample", type=int, default=0); ap.add_argument("--cache", default=""); ap.add_argument("--concurrency", type=int, default=10); 
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.input)))[: a.sample or None]
    asyncio.run(run(rows, a))
    with open(a.output, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    import collections; print(collections.Counter(r["casual_status"] for r in rows))
if __name__ == "__main__": main()
