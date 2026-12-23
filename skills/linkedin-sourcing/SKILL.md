---
name: linkedin-sourcing
description: "Find companies, creators and high-intent posts on LinkedIn for an ICP, then turn relevant engagers into a reviewed list. Use for: source from LinkedIn, find posts our buyers engage with, LinkedIn engagers."
---
# LinkedIn Sourcing

## 1. Build an angle matrix
Rows are buyer problems. Columns are sources: practitioners, competitors, communities, event hosts and trade media. Fill each cell with search phrases a buyer would use.

## 2. Qualify the source first
A post earns collection when its topic matches the problem, its audience matches the persona, and the engagement is recent. Read 20 commenters by hand. If fewer than about a third fit, skip the post.

## 3. Collect
Use an approved data provider or your own access, within the platform's terms and limits. Keep the post URL, date, person, engagement type and comment text.

## 4. Rank intent
| Engagement | Weight |
|---|---|
| Comment that describes the problem | High |
| Question about a solution | High |
| Repost with a view | Medium |
| Like | Low. Use as support only |

## 5. Clean
Remove competitors, employees of the author, job seekers, students and vendors. Check the current employer. Score with `/icp-score-leads`.

## Rules
- Do not write "saw you liked a post". Use the topic, not the surveillance.
- Report yield by source, so the next run starts with what worked.
