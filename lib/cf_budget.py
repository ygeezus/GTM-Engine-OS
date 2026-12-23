"""cf_budget — keep Cloudflare Workers AI inside the free daily allowance (or a set
monthly overage budget). Shared by every script that calls Workers AI or Clef.

Workers AI is capped so that a long run cannot create a surprise bill.

How the cap works:
  - Cloudflare gives 10,000 neurons per day free (account-wide, UTC day). Above that,
    $0.011 per 1,000 neurons. The Workers Paid $5 fee does NOT include extra neurons.
  - The guard reads the account's real neuron total for today from the Cloudflare
    GraphQL Analytics API (all sessions, all scripts), adds what this process spent since
    the last read, and refuses a call that would pass the cap.
  - Cap = CF_AI_DAILY_NEURONS (default 10,000 = the free allowance) per UTC day.
    CF_AI_MONTHLY_OVERAGE_USD (default 0) allows paid neurons above the daily cap until
    the month's overage reaches that amount.
  - Fail closed: if the usage read fails, the guard refuses. CF_AI_GUARD=off turns the
    guard off (only on purpose).


CLI:  python3 scripts/lib/cf_budget.py          # today's usage vs the cap
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GRAPHQL = "https://api.cloudflare.com/client/v4/graphql"
FREE_NEURONS_PER_DAY = 10_000
USD_PER_1K_NEURONS = 0.011
# Neurons per 1M tokens (input, output). Workers AI pricing page, read 2026-10-20.
# Clef omni and Clef full: derived from their $/M input price at $0.011 per 1,000 neurons.
NEURON_RATES = {
    "@cf/openai/gpt-oss-120b": (31_818, 68_182),
    "@cf/openai/gpt-oss-20b": (18_182, 27_273),
    "@cf/cloudflare/clef-flash": (3_455, 0),
    "@cf/cloudflare/clef-omni": (13_636, 0),
    "@cf/cloudflare/clef": (21_818, 0),
}
DEFAULT_RATE = (90_000, 250_000)  # unknown model: assume expensive, so the guard is strict
REFRESH_S = 60.0


class CFBudgetExceeded(RuntimeError):
    pass


def _env(key: str, default: str = "") -> str:
    v = os.environ.get(key, "")
    if v:
        return v
    env = REPO / ".env"
    if env.exists():
        for line in env.read_text(errors="ignore").splitlines():
            if line.startswith(key + "="):
                return line.split("=", 1)[1].split(" #", 1)[0].strip().strip('"').strip("'")
    return default


def neurons_for(model: str, tokens_in: int, tokens_out: int = 0) -> float:
    rin, rout = NEURON_RATES.get(model, DEFAULT_RATE)
    return tokens_in / 1e6 * rin + tokens_out / 1e6 * rout


def usage_by_day(since: str) -> dict[str, dict]:
    """{date: {neurons, calls, models{model: calls}}} from Cloudflare, account-wide, UTC days."""
    import httpx

    acct, tok = _env("CLOUDFLARE_ACCOUNT_ID"), _env("CLOUDFLARE_WORKERS_TOKEN")
    if not acct or not tok:
        raise CFBudgetExceeded("cannot read Workers AI usage: CLOUDFLARE_ACCOUNT_ID / CLOUDFLARE_WORKERS_TOKEN missing")
    q = ("{ viewer { accounts(filter:{accountTag:\"%s\"}) { aiInferenceAdaptiveGroups(limit:1000, "
         "filter:{datetime_geq:\"%sT00:00:00Z\"}) { dimensions { date modelId } sum { totalNeurons } count } } } }"
         % (acct, since))
    r = httpx.post(GRAPHQL, json={"query": q}, headers={"Authorization": f"Bearer {tok}"}, timeout=30)
    d = r.json()
    if d.get("errors") or not d.get("data"):
        raise CFBudgetExceeded(f"cannot read Workers AI usage: {(d.get('errors') or [{}])[0].get('message', r.status_code)}")
    out: dict[str, dict] = {}
    for x in d["data"]["viewer"]["accounts"][0]["aiInferenceAdaptiveGroups"]:
        day = out.setdefault(x["dimensions"]["date"], {"neurons": 0.0, "calls": 0, "models": {}})
        day["neurons"] += float(x["sum"]["totalNeurons"] or 0)
        day["calls"] += int(x["count"] or 0)
        m = x["dimensions"]["modelId"]
        day["models"][m] = day["models"].get(m, 0) + int(x["count"] or 0)
    return out


def overage_usd(neurons: float) -> float:
    return max(0.0, neurons - FREE_NEURONS_PER_DAY) / 1000 * USD_PER_1K_NEURONS


class Guard:
    """Thread-safe. Call reserve(model, est_in, est_out) before each Workers AI call, then
    record(model, real_in, real_out) after it. reserve() raises CFBudgetExceeded."""

    def __init__(self):
        self.enabled = _env("CF_AI_GUARD", "on").lower() != "off"
        self.daily_cap = float(_env("CF_AI_DAILY_NEURONS", str(FREE_NEURONS_PER_DAY)))
        self.monthly_overage_usd = float(_env("CF_AI_MONTHLY_OVERAGE_USD", "0"))
        self.lock = threading.Lock()
        self.base_today = 0.0
        self.month_overage = 0.0
        self.local = 0.0          # neurons this process spent since the last remote read
        self.read_at = 0.0
        self.day = ""

    def _refresh(self) -> None:
        now = datetime.now(timezone.utc)
        today = now.strftime("%Y-%m-%d")
        usage = usage_by_day(now.strftime("%Y-%m-01"))
        self.base_today = usage.get(today, {}).get("neurons", 0.0)
        self.month_overage = sum(overage_usd(v["neurons"]) for v in usage.values())
        self.local, self.read_at, self.day = 0.0, time.monotonic(), today

    def remaining_today(self) -> float:
        with self.lock:
            if time.monotonic() - self.read_at > REFRESH_S or not self.day:
                self._refresh()
            return max(0.0, self.daily_cap - self.base_today - self.local)

    def reserve(self, model: str, est_in: int, est_out: int = 0) -> None:
        if not self.enabled:
            return
        need = neurons_for(model, est_in, est_out)
        with self.lock:
            if (time.monotonic() - self.read_at > REFRESH_S or not self.day
                    or datetime.now(timezone.utc).strftime("%Y-%m-%d") != self.day):
                self._refresh()
            today = self.base_today + self.local
            if today + need <= self.daily_cap:
                self.local += need
                return
            extra_usd = overage_usd(today + need) - overage_usd(today)
            if self.month_overage + extra_usd <= self.monthly_overage_usd:
                self.local += need
                self.month_overage += extra_usd
                return
        raise CFBudgetExceeded(
            f"Workers AI cap reached: {today:,.0f} of {self.daily_cap:,.0f} neurons used today (UTC), month "
            f"overage ${self.month_overage:.2f} of ${self.monthly_overage_usd:.2f}. Use --backend bedrock, wait for "
            f"00:00 UTC, or raise CF_AI_DAILY_NEURONS / CF_AI_MONTHLY_OVERAGE_USD with the user's approval")

    def record(self, model: str, real_in: int, real_out: int, est_in: int, est_out: int = 0) -> None:
        """Swap the reserved estimate for the real token counts."""
        if not self.enabled:
            return
        with self.lock:
            self.local += neurons_for(model, real_in, real_out) - neurons_for(model, est_in, est_out)


_GUARD: Guard | None = None


def guard() -> Guard:
    global _GUARD
    if _GUARD is None:
        _GUARD = Guard()
    return _GUARD


if __name__ == "__main__":
    now = datetime.now(timezone.utc)
    u = usage_by_day(now.strftime("%Y-%m-01"))
    t = u.get(now.strftime("%Y-%m-%d"), {"neurons": 0, "calls": 0, "models": {}})
    g = Guard()
    print(json.dumps({"today_utc": now.strftime("%Y-%m-%d"), "neurons_today": round(t["neurons"]),
                      "daily_cap": g.daily_cap, "calls_today": t["calls"], "models_today": t["models"],
                      "month_overage_usd": round(sum(overage_usd(v["neurons"]) for v in u.values()), 2),
                      "monthly_overage_budget_usd": g.monthly_overage_usd, "guard": "on" if g.enabled else "off"},
                     indent=1))
    sys.exit(0)
