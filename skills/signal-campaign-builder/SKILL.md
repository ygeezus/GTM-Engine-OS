---
name: signal-campaign-builder
description: "Build an outbound campaign from a buying signal such as hiring, funding, technology, product usage or an event. Covers trigger logic, suppression, tiering, copy gate and measurement. Use for: build a signal campaign, hiring signal, funding signal, target companies that just did X."
---
# Signal Campaign Builder

## 1. Write the trigger in plain English
> "Contact <persona> at <segment> when <signal> happened in the last <n> days, unless <suppression>."

If you cannot write that sentence, do not build yet.

Suppress: open opportunities, customers, recent contacts, opt-outs and competitors.

## 2. Test the signal on the past
Take closed-won accounts and a baseline sample. Check how often the signal was present in the 90 days before each opportunity. If it is no more common than in the baseline, it is not a buying signal for you.

## 3. Capture and score
- Capture with an event where you can, and a poll where you must. Store the source URL and the event date.
- Score with `/buying-window`. Signals decide **order**. They never let a poor-fit account in.
- Two signals from one observation count once.

## 4. Route by tier
| Tier | Rule | Motion |
|---|---|---|
| A | Strong fit, live signal, second signal category | Rep-owned, multi-channel, manual first touch |
| B | Good fit, live signal | Email and LinkedIn, light review |
| C | Good fit, weak or old signal | Email only |

## 5. Write the copy
- Use the signal to choose the **problem**. Do not announce it. "Saw you are hiring" reads as surveillance.
- Model each variant on a real email that worked. Then run `/spam-guard`.
- Value test for Tier A: delete the call to action. If nothing useful is left, rewrite.

## 6. Decide the measure first
Set the metric, the sample size, the review date and the stop rule before launch. Report reply rate **per signal** against a no-signal control. Without a control you cannot claim lift.

## Output
Trigger statement, list with `signal_type, signal_date, signal_source, tier`, sequence, measurement plan.
