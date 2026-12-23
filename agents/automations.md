# Automations

Processes worth running on their own once they work by hand. Each one ends with a person, a record or a clear alert.

| Automation | Starts when | What happens | Ends with | Stop if |
|---|---|---|---|---|
| **Daily brief** | Each workday | Collect replies, meetings, approvals and problems | One short message | Nobody reads it |
| **Signal scan** | On a schedule | Find new signals, remove duplicates, rank | A short list for review | Most accounts do not fit |
| **Reply triage** | A reply arrives | Opt-outs first, then sort, draft and alert the owner | A draft waiting for approval | It cannot match the person |
| **Stale thread check** | Each workday | Find interested people with no answer | Drafts for the owner | A meeting is already booked |
| **Meeting prep** | Before each meeting | Read the CRM, research, write one page | A brief for the rep | The attendee is unknown. Ask |
| **Call to CRM** | A transcript is ready | Extract facts with quotes, propose updates | Changes for the rep to accept | No quote supports the field |
| **Usage to CRM** | On a schedule | Summarize usage for each account | Updated fields with a date | Too many accounts do not match |
| **CRM outcome audit** | Each day | Look for work with no owner and fields that disagree | An alert only when something is wrong | It cannot read the CRM. Alert |
| **Champion job changes** | On a schedule | Check past champions for new roles | A note to the person who knew them | The match is uncertain |
| **Closed-lost watch** | A release or renewal date | Match the event to old lost reasons | A list for the original rep | The deal was a poor fit |
| **Campaign debrief** | A campaign ends | Compare with the plan and collect lessons | A keep, change or stop decision | The sample is too small. Say so |
| **Weekly learning loop** | Each week | Collect results, judge, record, propose one change to a skill | A proposed edit for approval | Evidence is weak |

## From task to automation
`do it by hand -> write the steps -> save a skill -> run it on request -> review results -> schedule it`

Do not skip a step. Automating an unclear process only makes the mistakes faster.

## Every automation needs
- An owner and a page that explains it
- A way to run safely twice
- A spending limit
- A dry run
- A check from outside that it did its job

See [automation reliability](../skills/automation-reliability/SKILL.md) and the [n8n watchdog](../systems/n8n-watchdog/README.md).

Working code for several of these is in [`systems/`](../systems/README.md).
