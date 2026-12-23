---
name: jev-industry-classifier
description: "Assign an industry to a raw list of domains from website evidence and a fixed taxonomy, with parked and dead sites separated. Use for: classify these domains, what industry are these companies, tag a list with no firmographics."
---
# Industry Classifier

```bash
python3 skills/jev-industry-classifier/scripts/classify_industry.py --help
```
1. Read the site and record its state: live, parked, for sale, blocked or dead.
2. Collect cheap signals from the page.
3. Choose an industry from the fixed taxonomy in `taxonomy/`.
4. Send low-confidence rows to review.

## Rules
- The state of a site is not an industry. Keep it in its own column.
- Test on `evals/known_domains.csv` first, then on domains from your own market.
- Use the exact taxonomy label your data provider expects.

Shares its client code with `/jev-company-classifier`.
