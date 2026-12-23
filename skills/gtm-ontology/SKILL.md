---
name: gtm-ontology
description: "Define what GTM words and records mean, how they connect, and which system wins when two disagree. Use for: ontology, data model, source of truth, what counts as an MQL, define a qualified lead, field mapping."
---
# GTM Ontology

People and agents make bad decisions when "lead", "account" or "active" means three things. `ontology/gtm.yaml` holds one answer.

## Use it
1. Before you add a field or sync, find the entity and its **key** in the file.
2. If two systems disagree, the `source_of_truth` wins.
3. If a term is missing, add it with an owner. Do not invent a local meaning.
4. Run the check:
```bash
python3 ontology/check.py
```

## Adapt it to a company
1. List the systems and export 20 real records from each.
2. Interview sales, marketing and finance. Ask each one to define "qualified" and "active customer". Record the differences.
3. Set keys and sources first, then stages, then metrics.
4. Agree on each metric's numerator, denominator and clock.
5. Link wiki entities to ontology types, so an agent can move from a page to the live record.

## Ontology, wiki or CRM?
| Question | Place |
|---|---|
| What does this word mean, and which system wins? | Ontology |
| What have we learned, and how sure are we? | Wiki (`foundation/wiki-pattern.md`) |
| What is true for this account now? | CRM |
