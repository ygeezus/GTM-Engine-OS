# Meeting handoff

When someone books a meeting, the right rep hears about it once, with the context they need.

```bash
python3 systems/meeting-handoff/handoff.py
```

## What it gets right
- **Once.** Each meeting is announced a single time.
- **The right stage.** It looks at the stage when the meeting was booked, because other automation may have changed it since.
- **Colleagues.** It recognizes someone who was copied in and then booked.
- **Honest credit.** Outbound counts only if the person replied before booking.
- **A real owner.** The host first, then the account owner, then a named fallback.

## Connect it
Send it calendar bookings and CRM records. Post the result to Slack with who, when, what they asked and what was promised. Then trigger [meeting prep](../../skills/meeting-prep-dossier/SKILL.md).

Save the list of announced meetings in a database, not in memory.

**Status:** tested on sample data. Calendar, CRM and Slack connections are yours to add.
