---
name: buying-window
description: "Score whether an account has a reason to buy now, using dated signals that decay. Ranks accounts and never lets a poor fit through. Use for: who should we contact first, signal scoring, buying window, prioritize accounts."
---
# Buying Window

Fit asks "should we sell to them?" Timing asks "why now?" Keep the two scores apart.

```bash
python3 skills/buying-window/scripts/score.py --accounts skills/buying-window/fixtures/accounts.json --today 2026-01-15
```

## Rules in the code
1. **Signals decay.** Full weight to 30 days, then 0.75, 0.5, 0.25, and zero after 180.
2. **No date, half weight.** The output lists undated signals so the gap is visible.
3. **Priority needs three things:** good fit, one strong live signal, and a second signal *category*.
4. **One observation counts once.** "Hiring an SDR" and "5 open sales roles" come from the same job feed.
5. **Poor fit is suppressed, not deleted.** The score stays for audit.

`why_now` is for the rep. Do not paste it into an email.

## Set the weights
The sample weights are guesses. To replace them, compare how often each signal appears in accounts that bought against a baseline of similar accounts. Until then the score is a **sort order, not a probability**.

If a rep could not work the whole priority list this week, the rule is too loose.
