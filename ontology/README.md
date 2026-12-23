# Ontology

One agreed meaning for each go-to-market word, and one system that wins when two disagree.

- [**gtm.yaml**](gtm.yaml): the definitions of company, person, lead, deal, signal, stages and metrics
- [**check.py**](check.py): confirms the file is consistent

**Why it matters:** if sales, marketing and an AI agent each mean something different by "qualified", every report and automation built on it is wrong.

**To use it:** change the example systems and definitions to match your company, then run `python3 ontology/check.py`. The [gtm-ontology](../skills/gtm-ontology/SKILL.md) skill walks you through it.
