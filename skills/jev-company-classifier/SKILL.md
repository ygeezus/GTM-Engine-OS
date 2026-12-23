---
name: jev-company-classifier
description: "Classify companies against a target type with a calibrated decision model that returns probabilities, so code can set thresholds and send unsure rows to review. Use for: classify at scale, probability of fit, yes/no/review."
---
# Calibrated Company Classifier

A normal LLM says "yes". A calibrated model says "yes, 0.82". That lets you choose a threshold and measure it.

```bash
python3 skills/jev-company-classifier/scripts/classify.py --help
```

## How it works
1. The target file in `targets/` holds the questions, thresholds and look-alike types.
2. The model answers narrow questions: is this the right company, does it match, which type is it?
3. **Code** combines the answers into `fit`, `not_fit` or `review`.
4. A checkpoint stores answers, so you can change thresholds without new calls.

## Rules
- One company per request.
- Thresholds in the sample targets are starting points. Label a gold set and tune against it.
- Pin the model version. Tune again after a change.
- Keep `review` rows out of campaigns until a person decides.

Needs `TYPESAFE_API_KEY`. `scripts/backends.py` holds alternatives.
