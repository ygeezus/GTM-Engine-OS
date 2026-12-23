# n8n watchdog

Runs **outside** n8n and sends a Slack DM when n8n stops finishing work. Standard library only.

| Variable | Meaning |
|---|---|
| `N8N_BASE_URL` | Your n8n address |
| `N8N_API_KEY` | n8n public API key |
| `SLACK_BOT_TOKEN` | Bot token with `chat:write` |
| `SLACK_DM_USER` | Slack user ID that gets the alert |
| `CRITICAL_WORKFLOWS` | Comma-separated workflow IDs that must stay active |
| `STALE_MIN` | Minutes without a finished run before it alerts. Default 30 |

```bash
python3 watchdog.py --once --dry   # one check, sends nothing
python3 watchdog.py                # loop
```

It needs at least one active workflow that saves successful runs more often than `STALE_MIN`. It checks finished runs, because queued runs look fresh while the worker is dead.
