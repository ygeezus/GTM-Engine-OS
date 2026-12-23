# Signal engine

Collects buying signals from every source and turns them into one short list: who to talk to, and why now.

```bash
python3 systems/signal-engine/engine.py
```

## What it does
1. Cleans the company domain, so one account is one account.
2. Drops repeats, unknown companies and events with no source, and counts each reason.
3. Ranks with [buying window](../../skills/buying-window/SKILL.md): fit first, then fresh signals, then a second kind of evidence.
4. Sends customers and open deals to their owner, not to outreach.
5. Limits the list, so a person can act on it.

## Connect it
Every source writes the same small event: `domain, type, date, source`. Useful sources are job posts, funding news, job changes, website visits, product usage, LinkedIn engagement and events. The [motions](../../motions/README.md) explain each one.

Run it daily. If people stop using the list, the signals are weak or the list is too long.

**Status:** tested on sample data. Signal weights are starting guesses. See [signal testing](../../knowledge/signal-testing.md).
