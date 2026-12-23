# CRM sync

Keeps the CRM current from replies, calls, meetings and enrichment, without damaging what people entered.

```bash
python3 systems/crm-sync/crm_sync.py
```

## Rules the code enforces
- **Fill gaps only.** A person's value stays.
- **Move forward only.** A stage never goes back.
- **People judge.** Automation never sets or changes qualified or disqualified.
- **Active owners only.** Some CRMs accept an owner who has left.
- **Read it back.** An accepted write is not a kept write.
- **Respect newer edits.** If someone changed the field in the meantime, leave it.

## Connect it
Give it two functions, `read` and `write`, for your CRM. Always show the plan first: `plan` lists every change and every skip with a reason. Save the log, so any change can be traced and undone.

Then run [crm-outcome-audit](../../skills/crm-outcome-audit/SKILL.md) daily from somewhere else.

**Status:** tested with a stand-in CRM. The real CRM connection is yours to add.
