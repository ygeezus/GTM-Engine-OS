---
name: icp-score-leads
description: "Score a batch of accounts against a written ICP rubric with an LLM, one record per call, with reasons and a resumable run. Use for: score these leads, tier this list, run the ICP on this CSV."
---
# ICP Score Leads

## Before you start
- Find the highest-version rubric for this company. Say which file and version you will use, and wait for a yes.
- A rubric with unfilled placeholders is not a rubric. Stop and run `/icp-architect`.

## Process
1. **Check inputs.** Fit needs more than an industry tag. Aim for description, size, location and website text.
2. **Hand-label 30 rows** before you look at model output.
3. **Test 10 rows,** then the 30. Report agreement, and read every disagreement.
4. **Run the batch.** One company per call, temperature 0, strict JSON. Batching companies lets one bias the next.
5. **Validate in code:** allowed tiers, score range, reason present, row count equal to input.
6. **Spot-check** both sides of each tier line.

## Rules
- Paste the rubric verbatim. Do not summarize it into the prompt.
- Do not cache failures. A failed row is unscored, not a poor fit.
- Use a second model as a fallback, and record which model scored each row.
- State the cost before the full run.

## Output
All original columns plus `icp_tier, icp_score, icp_reason, icp_disqualifier, confidence, rubric_version, model`.
