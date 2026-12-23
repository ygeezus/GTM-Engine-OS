---
name: segment
description: "Define one target segment before building a list: criteria, volume, signals, pain, offer and disqualifiers. Use for: define a segment, who should we target, build a segment for [vertical]."
---
# Segment

Turn a loose idea ("mid-market fintech") into a definition someone else could build a list from.

## Process
1. Read the ICP and any win/loss findings. If there are none, label the segment a hypothesis.
2. Sort every criterion into one of three jobs (see `knowledge/segmentation-model.md`):
   - **Split axis:** creates a separate campaign. Use only when the copy changes. Two or three at most.
   - **Filter:** in or out of the list. Record the reason for each removal.
   - **Ranking column:** sets order, ask size or angle. Most criteria belong here.
3. Estimate volume from a real count query, not a guess. State the source.
4. Name the look-alikes that must fail. A keyword search will catch them.
5. Write the definition and save it to `segments/<name>.md`.

## Output
```markdown
# Segment: <name>
Status: hypothesis | testing | proven      Date:
Criteria: industry, headcount, geography, other
Look-alikes to exclude:
Volume: <count> companies (source, date); expected reachable contacts:
Signals that suggest timing:
Pain, in the buyer's words (source):
Offer and proof:
Why it should convert (evidence, not opinion):
Kill rule: stop if <metric> is below <value> after <n> contacts
```
