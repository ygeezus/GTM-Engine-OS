"""n8n liveness watchdog. Runs OUTSIDE the n8n cluster and DMs Slack when n8n stops doing work.

Why: a worker can die while the main service still answers /healthz and queues webhooks. n8n cannot watch itself, so
this process posts to Slack directly.

Checks (every CHECK_EVERY_S seconds):
  primary_down    GET /healthz is not 200.
  api_down        The n8n public API does not answer.
  worker_stale    The newest FINISHED execution (stoppedAt) is older than STALE_MIN minutes.
                  Do not use startedAt: queued runs (status "new") carry a fresh startedAt while the
                  Worker is dead, and a crashed run can stay "running" for hours.
  queue_stuck     An execution has status "new" and is older than QUEUE_STUCK_MIN minutes.
  wf_inactive:ID  A workflow in CRITICAL_WORKFLOWS is not active.

Liveness depends on at least one active workflow that saves successful runs and runs at least every
STALE_MIN minutes.

Alerts: one DM when a problem starts, a reminder every REMIND_EVERY_MIN minutes while it lasts, one DM when
it clears. One DM at start-up, and one daily heartbeat at HEARTBEAT_UTC_HOUR, so a dead watchdog is noticed.
State lives in memory. A restart sends the start-up DM and re-reports open problems once.

Usage:
  python3 watchdog.py               # loop forever (Railway service)
  python3 watchdog.py --once --dry  # one check, print the DMs, send nothing
  python3 watchdog.py --test-dm     # send one test DM and exit
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

log = logging.getLogger("n8n-watchdog")

N8N = os.environ.get("N8N_BASE_URL", "").rstrip("/")
N8N_KEY = os.environ.get("N8N_API_KEY", "")
SLACK_TOKEN = os.environ.get("SLACK_BOT_TOKEN", "")
SLACK_TO = os.environ.get("SLACK_DM_USER", "")
STALE_MIN = float(os.environ.get("STALE_MIN", "30"))
QUEUE_STUCK_MIN = float(os.environ.get("QUEUE_STUCK_MIN", "15"))
CHECK_EVERY_S = int(os.environ.get("CHECK_EVERY_S", "300"))
REMIND_EVERY_MIN = float(os.environ.get("REMIND_EVERY_MIN", "60"))
HEARTBEAT_UTC_HOUR = int(os.environ.get("HEARTBEAT_UTC_HOUR", "14"))
CRITICAL = [w.strip() for w in os.environ.get(
    "CRITICAL_WORKFLOWS", "").split(",") if w.strip()]
FINISHED = {"success", "error", "crashed", "canceled"}


def now() -> datetime:
    return datetime.now(timezone.utc)


def parse_ts(s: str | None) -> datetime | None:
    if not s:
        return None
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def http(url: str, headers: dict | None = None, data: bytes | None = None, timeout: int = 20) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers=headers or {}, data=data, method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def n8n_get(path: str, **q) -> dict:
    code, body = http(f"{N8N}/api/v1/{path}?{urllib.parse.urlencode(q)}", {"X-N8N-API-KEY": N8N_KEY})
    if code != 200:
        raise RuntimeError(f"GET {path} -> HTTP {code}: {body[:200]!r}")
    return json.loads(body)


def check() -> tuple[dict[str, str], str]:
    """Return ({problem_key: message}, one-line status)."""
    problems: dict[str, str] = {}
    t = now()
    try:
        code, _ = http(f"{N8N}/healthz", timeout=15)
        if code != 200:
            problems["primary_down"] = f"n8n Primary /healthz returned HTTP {code}."
    except Exception as e:  # noqa: BLE001 - any network failure is the signal
        problems["primary_down"] = f"n8n Primary /healthz did not answer: {e}."

    try:
        ex = n8n_get("executions", limit=100)["data"]
    except Exception as e:  # noqa: BLE001
        problems["api_down"] = f"n8n API did not answer: {str(e)[:200]}."
        return problems, "api_down"

    done = [parse_ts(e.get("stoppedAt")) for e in ex if e.get("status") in FINISHED and e.get("stoppedAt")]
    newest = max(done) if done else None
    age = (t - newest).total_seconds() / 60 if newest else None
    if age is None or age > STALE_MIN:
        seen = f"{age:.0f} min ago ({newest:%H:%M} UTC)" if newest else "not in the newest 100 runs"
        problems["worker_stale"] = (
            f"No n8n run has finished for over {STALE_MIN:.0f} min. Newest finished run: {seen}. "
            "The Worker may be down. Check the Worker logs "
            "for Redis ETIMEDOUT or a crash loop.")

    queued = [e for e in ex if e.get("status") == "new" and parse_ts(e.get("startedAt"))]
    stuck = [e for e in queued if (t - parse_ts(e["startedAt"])).total_seconds() / 60 > QUEUE_STUCK_MIN]
    if stuck:
        oldest = min(parse_ts(e["startedAt"]) for e in stuck)
        problems["queue_stuck"] = (
            f"{len(stuck)} n8n runs have waited in the queue for over {QUEUE_STUCK_MIN:.0f} min "
            f"(oldest since {oldest:%H:%M} UTC). The Primary queues work, but no Worker takes it.")

    for wid in CRITICAL:
        try:
            w = n8n_get(f"workflows/{wid}")
            if not w.get("active"):
                problems[f"wf_inactive:{wid}"] = f"Critical n8n workflow `{wid}` ({w.get('name')}) is not active."
        except Exception as e:  # noqa: BLE001
            problems[f"wf_inactive:{wid}"] = f"Could not read critical workflow `{wid}`: {str(e)[:150]}."

    status = (f"newest finished run {age:.1f} min ago, {len(queued)} queued, "
              f"{len(stuck)} stuck, problems={sorted(problems) or 'none'}") if age is not None else "no finished runs"
    return problems, status


def slack(text: str, dry: bool) -> None:
    if dry:
        log.info("DRY DM: %s", text)
        return
    code, body = http("https://slack.com/api/chat.postMessage",
                      {"Authorization": f"Bearer {SLACK_TOKEN}", "Content-Type": "application/json; charset=utf-8"},
                      json.dumps({"channel": SLACK_TO, "text": text, "unfurl_links": False}).encode())
    ok = code == 200 and json.loads(body).get("ok")
    if not ok:
        log.error("Slack post failed: HTTP %s %s", code, body[:200])
    else:
        log.info("Slack DM sent")


def run(once: bool, dry: bool) -> None:
    open_problems: dict[str, dict] = {}  # key -> {"since": datetime, "last": datetime}
    last_heartbeat_day = None
    first = True
    while True:
        try:
            problems, status = check()
        except Exception as e:  # noqa: BLE001 - never let the watchdog die on one bad check
            problems, status = {"watchdog_error": f"Watchdog check failed: {str(e)[:200]}."}, "watchdog_error"
        log.info(status)
        t = now()
        if first:
            head = ":dog2: n8n watchdog started."
            body = "\n".join(f"• {m}" for m in problems.values()) or "n8n looks healthy: " + status + "."
            slack(f"{head}\n{body}", dry)
            for k in problems:
                open_problems[k] = {"since": t, "last": t}
            first = False
        else:
            for k, msg in problems.items():
                p = open_problems.get(k)
                if p is None:
                    open_problems[k] = {"since": t, "last": t}
                    slack(f":rotating_light: *n8n problem:* {msg}", dry)
                elif (t - p["last"]).total_seconds() / 60 >= REMIND_EVERY_MIN:
                    mins = (t - p["since"]).total_seconds() / 60
                    p["last"] = t
                    slack(f":rotating_light: *Still open ({mins:.0f} min):* {msg}", dry)
            for k in [k for k in open_problems if k not in problems]:
                mins = (t - open_problems.pop(k)["since"]).total_seconds() / 60
                slack(f":white_check_mark: *n8n recovered:* `{k}` cleared after {mins:.0f} min. Now: {status}.", dry)
        if t.hour == HEARTBEAT_UTC_HOUR and last_heartbeat_day != t.date():
            last_heartbeat_day = t.date()
            if not open_problems:
                slack(f":dog2: n8n watchdog daily check: healthy. {status}.", dry)
        if once:
            return
        time.sleep(CHECK_EVERY_S)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", stream=sys.stdout)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--once", action="store_true", help="run one check and exit")
    ap.add_argument("--dry", action="store_true", help="print DMs instead of sending them")
    ap.add_argument("--test-dm", action="store_true", help="send one test DM and exit")
    a = ap.parse_args()
    missing = [k for k, v in {"N8N_API_KEY": N8N_KEY, "SLACK_BOT_TOKEN": SLACK_TOKEN,
                              "SLACK_DM_USER": SLACK_TO}.items() if not v and not (a.dry and k != "N8N_API_KEY")]
    if missing:
        sys.exit(f"missing env: {', '.join(missing)}")
    if a.test_dm:
        slack(":dog2: n8n watchdog test DM. If you read this, the alert path works.", a.dry)
        return
    run(a.once, a.dry)


if __name__ == "__main__":
    main()
