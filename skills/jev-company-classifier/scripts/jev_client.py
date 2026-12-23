"""jev_client — the shared TypeSafe Jev client for the jev-company-classifier and
jev-icp-scorer skills.

Shared module. It lives in jev-company-classifier/scripts/. The jev-icp-scorer skill
imports it by path (see score.py). Change it here only.

Rules this module enforces:
- One host only: https://api.typesafe.ai/v1/systemone. The URL is a constant. An
  assertion checks it at import time and again on every request. TYPESAFE_BASE_URL
  is ignored on purpose.
- The API key comes from the env var TYPESAFE_API_KEY, or else from the
  TYPESAFE_API_KEY line in the repo .env. The key is never logged, never printed,
  and never written to an output file. Error text is scrubbed of the key.
- The model is pinned (default jev-1.13.0). Every response records the model that
  answered.
- One record per request. Callers send one company per call. Batching records
  shifts probabilities (jev-gtm-cookbook README).
- Bounded rate: a token bucket caps requests per second at 40 or lower.
- Retry on 408, 429, 5xx and 529 with exponential backoff and jitter. Honors
  retry-after and retry-after-ms. 401, 403 and 422 fail at once.
- MockJevClient returns deterministic fake answers in the real response shape, so
  every skill can run offline with no key and no network.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import random
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

log = logging.getLogger("jev")

ENDPOINT = "https://api.typesafe.ai/v1/systemone"
ALLOWED_HOST = "api.typesafe.ai"
ALLOWED_PATH = "/v1/systemone"
# Lookalike domains seen in the wild. They are never valid hosts.
BANNED_HOSTS = ("jevtypesafeai.com", "jevmodel.org", "typosafe.lol")

DEFAULT_MODEL = "jev-1.13.0"
PRICE_PER_MTOK_INPUT = 0.042  # USD per 1M input tokens. Output tokens are free.
MAX_RPS = 40.0  # Docs rate limit: 40 requests per second.
MAX_TPS = 100_000.0  # Docs rate limit: 100K input tokens per second.
RETRY_BUDGET_S = 30.0  # Total sleep budget for our own backoff on one request (SDK default).
MAX_RETRY_AFTER_S = 120.0  # Longest single wait we honor when the server sends retry-after.
RETRY_STATUSES = frozenset({408, 429, 500, 502, 503, 504, 529})
REPO = Path(__file__).resolve().parents[3]


def _check_url(url: str) -> None:
    """Raise if the URL is not exactly the one allowed TypeSafe endpoint."""
    u = urlparse(url)
    host = (u.hostname or "").lower()
    if host in BANNED_HOSTS or any(host.endswith("." + b) for b in BANNED_HOSTS):
        raise RuntimeError(f"banned lookalike host: {host}")
    if u.scheme != "https" or host != ALLOWED_HOST or u.path != ALLOWED_PATH or u.port not in (None, 443):
        raise RuntimeError(f"refusing non-TypeSafe URL: {u.scheme}://{host}{u.path}")


_check_url(ENDPOINT)
assert ENDPOINT == "https://api.typesafe.ai/v1/systemone", "Jev endpoint was changed"


class JevError(RuntimeError):
    """A Jev call failed. `status` is the HTTP status, or 0 for a network error."""

    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.status = status


# ── key ───────────────────────────────────────────────────────────────────────
def load_api_key() -> str:
    """Return TYPESAFE_API_KEY from the environment or the repo .env.

    Only that one line of .env is read. The value never reaches a log."""
    key = os.environ.get("TYPESAFE_API_KEY", "").strip()
    if key:
        return key
    env = REPO / ".env"
    if env.exists():
        for line in env.read_text(errors="ignore").splitlines():
            line = line.strip()
            if line.startswith("export "):
                line = line[len("export "):].strip()
            if line.startswith("TYPESAFE_API_KEY="):
                val = line.partition("=")[2].strip()
                if val[:1] in ("'", '"') and val[-1:] == val[:1] and len(val) >= 2:
                    return val[1:-1]
                return val.split(" #", 1)[0].split("\t#", 1)[0].strip()
    return ""


def scrub(text: str, secret: str) -> str:
    """Remove the secret from any text before it is logged or stored."""
    if secret and secret in text:
        text = text.replace(secret, "[REDACTED]")
    return text


# ── cost ──────────────────────────────────────────────────────────────────────
def estimate_tokens(payload: dict) -> int:
    """Rough input-token estimate: 1 token per 4 characters of request JSON."""
    return max(1, len(json.dumps(payload, ensure_ascii=False)) // 4)


def cost_usd(input_tokens: int) -> float:
    return input_tokens * PRICE_PER_MTOK_INPUT / 1_000_000


# ── rate limiter ──────────────────────────────────────────────────────────────
class RateLimiter:
    """Two thread-safe buckets: requests per second and input tokens per second.
    Each bucket holds 1 second of budget. The docs limits are 40 req/s and 100K tok/s."""

    def __init__(self, rps: float, tps: float = MAX_TPS):
        if rps <= 0 or rps > MAX_RPS:
            raise ValueError(f"rps must be in (0, {MAX_RPS}], got {rps}")
        if tps <= 0 or tps > MAX_TPS:
            raise ValueError(f"tps must be in (0, {MAX_TPS:.0f}], got {tps}")
        self.rps, self.tps = rps, tps
        self.req, self.tok = rps, tps
        self.updated = time.monotonic()
        self.lock = threading.Lock()

    def acquire(self, tokens: int = 0) -> None:
        need = min(float(tokens), self.tps)  # a request larger than the bucket waits for a full bucket
        while True:
            with self.lock:
                now = time.monotonic()
                dt = now - self.updated
                self.req = min(self.rps, self.req + dt * self.rps)
                self.tok = min(self.tps, self.tok + dt * self.tps)
                self.updated = now
                if self.req >= 1 and self.tok >= need:
                    self.req -= 1
                    self.tok -= need
                    return
                wait = max((1 - self.req) / self.rps if self.req < 1 else 0.0,
                           (need - self.tok) / self.tps if self.tok < need else 0.0)
            time.sleep(max(wait, 0.001))


# ── usage meter ───────────────────────────────────────────────────────────────
@dataclass
class Usage:
    calls: int = 0
    failed: int = 0
    retries: int = 0
    input_tokens: int = 0
    estimated_tokens: int = 0
    lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def add(self, *, estimated: int, actual: int | None, ok: bool, retries: int) -> None:
        with self.lock:
            self.calls += 1
            self.retries += retries
            self.estimated_tokens += estimated
            self.input_tokens += actual if actual is not None else estimated
            if not ok:
                self.failed += 1

    def summary(self) -> str:
        return (f"calls={self.calls} failed={self.failed} retries={self.retries} "
                f"input_tokens={self.input_tokens} (estimated {self.estimated_tokens}) "
                f"est_cost_usd={cost_usd(self.input_tokens):.6f} at ${PRICE_PER_MTOK_INPUT}/Mtok")


# ── real client ───────────────────────────────────────────────────────────────
def build_payload(state: dict, questions: dict, model: str) -> dict:
    return {"model": model, "state": state, "questions": questions}


class JevClient:
    """Thread-safe synchronous client. Share one instance across worker threads."""

    def __init__(self, model: str = DEFAULT_MODEL, rps: float = MAX_RPS, timeout: float = 30.0,
                 max_attempts: int = 6, api_key: str | None = None, retry_budget_s: float = RETRY_BUDGET_S,
                 max_retry_after_s: float = MAX_RETRY_AFTER_S):
        import httpx

        self.model = model
        self._key = api_key if api_key is not None else load_api_key()
        if not self._key:
            raise SystemExit("TYPESAFE_API_KEY is not set (env or repo .env). Use --mock or --dry-run to test offline.")
        self.limiter = RateLimiter(rps)
        self.max_attempts = max_attempts
        self.retry_budget_s = retry_budget_s
        self.max_retry_after_s = max_retry_after_s
        self.usage = Usage()
        self._http = httpx.Client(timeout=timeout, follow_redirects=False,
                                  event_hooks={"request": [self._guard]})

    @staticmethod
    def _guard(request) -> None:  # httpx request hook: last check before bytes leave
        _check_url(str(request.url))

    def close(self) -> None:
        self._http.close()

    def ask(self, state: dict, questions: dict) -> dict:
        """Send one record. Return the parsed response. Raise JevError on failure."""
        import httpx

        payload = build_payload(state, questions, self.model)
        est = estimate_tokens(payload)
        headers = {"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"}
        last: JevError | None = None
        attempt = 0
        slept = 0.0

        def pause(seconds: float, server: bool = False) -> bool:
            """Sleep before the next attempt. False = no attempt left or budget spent.
            N8: a server retry-after is honored up to max_retry_after_s per wait, outside
            the backoff budget, so a long retry-after waits instead of giving up."""
            nonlocal slept
            if attempt >= self.max_attempts:
                return False
            if server:
                wait = min(seconds, self.max_retry_after_s)
                if seconds > self.max_retry_after_s:
                    log.warning("retry-after %.0fs is above the %.0fs max. Waiting %.0fs", seconds,
                                self.max_retry_after_s, wait)
                time.sleep(wait)
                return True
            if slept + seconds > self.retry_budget_s:
                return False
            time.sleep(seconds)
            slept += seconds
            return True

        for attempt in range(1, self.max_attempts + 1):
            self.limiter.acquire(est)
            try:
                resp = self._http.post(ENDPOINT, json=payload, headers=headers)
            except httpx.HTTPError as exc:
                last = JevError(scrub(f"network error: {type(exc).__name__}: {exc}", self._key), 0)
                if not pause(_backoff(attempt)):
                    break
                continue
            if resp.status_code == 200:
                try:
                    body = resp.json()
                except ValueError:
                    body = None
                if not isinstance(body, dict) or not isinstance(body.get("answers"), dict):
                    last = JevError("response body is not a JSON object with an answers map", 200)
                    if not pause(_backoff(attempt)):
                        break
                    continue
                actual = (body.get("usage") or {}).get("input_tokens") if isinstance(body.get("usage"), dict) else None
                self.usage.add(estimated=est, actual=actual if isinstance(actual, int) else None, ok=True,
                               retries=attempt - 1)
                body.setdefault("model", self.model)
                body["_request_id"] = resp.headers.get("x-typesafe-request-id", "")
                return body
            last = JevError(scrub(f"HTTP {resp.status_code}: {resp.text[:300]}", self._key), resp.status_code)
            if resp.status_code not in RETRY_STATUSES:
                break
            ra = _retry_after(resp.headers)
            if not (pause(ra, server=True) if ra else pause(_backoff(attempt))):
                break
        self.usage.add(estimated=est, actual=0, ok=False, retries=max(0, attempt - 1))
        raise last or JevError("unknown failure")


def _backoff(attempt: int) -> float:
    return min(20.0, 0.5 * 2 ** (attempt - 1)) + random.random() * 0.25


def _retry_after(headers) -> float:
    """Seconds from retry-after-ms or retry-after (seconds form). 0 when absent or not a number.
    The caller caps the wait at max_retry_after_s."""
    ms = headers.get("retry-after-ms")
    if ms:
        try:
            return max(0.0, float(ms) / 1000.0)
        except ValueError:
            pass
    s = headers.get("retry-after")
    if s:
        try:
            return max(0.0, float(s))
        except ValueError:
            return 0.0
    return 0.0


# ── mock client ───────────────────────────────────────────────────────────────
def _unit(*parts: str) -> float:
    """Deterministic number in [0, 1) from the given strings."""
    h = hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()
    return int(h[:12], 16) / float(16 ** 12)


def _skew(u: float) -> float:
    """Push a uniform value toward 0 or 1, so mock answers fill all three bands."""
    if u < 0.4:
        return round(u * 0.25, 3)          # 0.00-0.10
    if u > 0.6:
        return round(0.9 + (u - 0.6) * 0.25, 3)  # 0.90-1.00
    return round(0.3 + (u - 0.4) * 2.0, 3)  # 0.30-0.70 (the review band)


def choice_confidence(probs: list[float]) -> float:
    n = len(probs)
    return (max(probs) - 1 / n) / (1 - 1 / n) if n > 1 else 1.0


def score_confidence(probs: list[float]) -> float:
    n = len(probs)
    m = probs.index(max(probs))
    spread = sum(p * abs(i - m) for i, p in enumerate(probs))
    even = sum(abs(i - (n - 1) / 2) for i in range(n)) / n
    return max(0.0, 1 - spread / even) if even else 1.0


def mock_answers(seed: str, questions: dict, low: frozenset[str] = frozenset()) -> dict:
    """Fake answers in the exact HTTP response shape. Same seed -> same answers.
    Question ids in `low` (for example exclusions) mostly get low Noul values."""
    out: dict = {}
    for qid, q in questions.items():
        t = q.get("type")
        if t == "noul":
            u = _unit(seed, qid)
            out[qid] = {"type": "noul", "noul": _skew(u * 0.42 if qid in low else u)}
        elif t == "choice":
            keys = list((q.get("criteria") or {}).keys())
            raw = [(_unit(seed, qid, k) ** 3) + 1e-6 for k in keys]
            top = int(_unit(seed, qid, "top") * len(keys))
            raw[top] += 1.5 * _unit(seed, qid, "margin")
            s = sum(raw)
            probs = [round(r / s, 4) for r in raw]
            pm = dict(zip(keys, probs))
            best = max(pm, key=pm.get)
            out[qid] = {"type": "choice", "choice": best, "probabilities": pm,
                        "confidence": round(choice_confidence(probs), 4)}
        elif t == "score":
            levels = q.get("criteria") or []
            n = len(levels)
            raw = [(_unit(seed, qid, str(i)) ** 2) + 1e-6 for i in range(n)]
            peak = int(_unit(seed, qid, "peak") * n)
            raw[peak] += 2.0 * _unit(seed, qid, "margin")
            s = sum(raw)
            probs = [r / s for r in raw]
            out[qid] = {"type": "score", "score": round(sum(i * p for i, p in enumerate(probs)), 4),
                        "legend": {str(i): lv if isinstance(lv, str) else json.dumps(lv) for i, lv in enumerate(levels)},
                        "probabilities": {str(i): round(p, 4) for i, p in enumerate(probs)},
                        "confidence": round(score_confidence(probs), 4)}
    return out


class MockJevClient:
    """Offline stand-in for JevClient. No key, no network, deterministic answers."""

    def __init__(self, model: str = DEFAULT_MODEL, low: frozenset[str] = frozenset(), **_ignored):
        self.model = model
        self.low = frozenset(low)
        self.usage = Usage()

    def close(self) -> None:
        pass

    def ask(self, state: dict, questions: dict) -> dict:
        payload = build_payload(state, questions, self.model)
        est = estimate_tokens(payload)
        seed = json.dumps(state, sort_keys=True, ensure_ascii=False)[:4000]
        body = {"model": self.model, "answers": mock_answers(seed, questions, self.low),
                "usage": {"input_tokens": est, "output_tokens": 0}, "_request_id": "mock", "_mock": True}
        self.usage.add(estimated=est, actual=est, ok=True, retries=0)
        return body


def make_client(*, mock: bool, model: str, rps: float, timeout: float = 30.0,
                mock_low: frozenset[str] = frozenset()):
    if rps > MAX_RPS:
        log.warning("rps %.1f is above the %.0f req/s limit. Capping at %.0f", rps, MAX_RPS, MAX_RPS)
        rps = MAX_RPS
    if mock:
        return MockJevClient(model=model, low=mock_low)
    return JevClient(model=model, rps=rps, timeout=timeout)
