---
name: jev-email-match
description: "Check that an enriched email belongs to this person at this company, before upload. Free code rules decide most rows and a model judges the rest. Use for: wrong person emails, does this email match, email and name mismatch."
---
# Email Match

A deliverable email can still belong to a colleague, a shared inbox or an old employer. A verifier will not tell you.

```bash
python3 skills/jev-email-match/scripts/email_match.py --input leads.csv --output out.csv --dry-run
```
| Question | Tool |
|---|---|
| Will it deliver? | `/email-verify` |
| Is it this person, at this company? | This skill |

Code checks syntax, free mail, role addresses, name patterns and domain match. The model sees only what is left. Results are `match`, `mismatch` or `review`.

Remove mismatches with a reason. Review the unsure rows by hand.
