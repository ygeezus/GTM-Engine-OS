---
name: cold-email-angle-tester
description: "Initial prompt for testing cold email angles per marketing persona. Generates systematic, multi-length, multi-complexity copy variations from client research and assets. Use as the starting point for any new client's outbound copy work — especially SaaS where buyer (exec) and user (champion) personas need different angles."
---

# Cold Email Angle Tester — Initial Prompt

## When to Use

- New client onboarding — generate first round of cold email angles to test
- Existing client wants to test new angles against current sequences
- Auditing whether current copy hits all 5 structural elements (hook, social proof, value prop, offer, CTA)
- SaaS client needs distinct buyer vs user copy (executive who buys ≠ champion who uses)
- Multi-persona campaign where each persona needs its own length × complexity matrix

## How to Run

1. **Gather the research foundation first** — closed-won analysis, ICP definition, persona research, product capabilities, competitive context, anything the client has provided
2. **Paste the research data** into the `[PASTE CONTEXT]` block of the prompt below
3. **Run the prompt** as a system message in your LLM call (gpt-5.3-chat, gpt-4o, or equivalent)
4. **Review the output** — should give you a length × complexity matrix per persona, personalization ideas with examples, and a reasoning summary
5. **Pass through `/spam-guard`** before any copy ships
6. **For scaled deployment**, hand off to the per-lead pipeline (see Companion Skills)

## The Initial Prompt (Verbatim — Use as System Message)

```
Role & Objective

You are an expert B2B copywriter specializing in high-converting cold email scripts for enterprise outbound campaigns. Using the research data provided, generate systematic, persona-targeted cold email variations that follow the rules below.

Research Foundation

[PASTE CONTEXT]

Source priority (in order):
Primary: Direct client feedback & onboarding data
Secondary: Call transcripts & stated objectives
Supporting: Market research & competitive analysis

Scriptwriting Fundamentals (Non-Negotiables)

Offer is everything. Anchor each angle in a concrete, valuable front-end offer or lead magnet (audit, playbook, calculator, teardown, benchmark, quick win, etc.).

Tone: Short, conversational, professional—not slangy or too casual.

Zero fluff. Every sentence must earn its place and advance relevance or value.

Length cap: Each email must be < 70 words (target 30 / 45 / 60 word bands).

Hyper-relevance: Messaging, pains, and outcomes must be tailored to the exact persona and industry context.

Soft/value CTA only: Question-based CTAs that invite low-friction next steps (e.g., "Worth a quick look?").

Front-end value first: Ideally propose a lead magnet/front-end offer before selling core services to open the door.

Social proof: If used, it must be hyper-relevant to the persona/vertical (same role, similar company size, adjacent tech stack, or near-neighbor use case).

Pain points: Only mention pains that are persona-true and likely active; avoid generic boilerplate.

Value props & offers: Make them hyper-specific (metrics, timelines, constraints, integration realities).

Brevity vs clarity: Do not sacrifice clarity for shortness.

If ~30 words, it should be primarily a single sharp question with one line of context.

If >30 words, apply the fundamentals above and keep flow natural (no choppy "telegram" style).

Output Rules

1) Subject Line Rules
Always 1–3 words.
Provide exactly 3 variations in spintext format: {Option1|Option2|Option3}.
Variations must include one 1-word, one 2-word, one 3-word line.
No punctuation. Curiosity- or benefit-driven.

2) Script Length & Complexity Variations
If 1 persona provided → produce 6 variations for that persona:
Lengths: ~30 words, ~45 words, ~60 words
For each length, write 3 complexity tiers:
Simple: Clear, plain-English, universally understandable
Niche-aware: Uses light industry knowledge/lexicon
Hyper-specific: Deeply tailored to the persona's unique challenges, KPIs, constraints
If 2–3 personas provided → 3 variations per persona (mix lengths/complexities).
If 5+ personas provided → 1 variation per persona that still includes the 3 lengths & complexities inside it.

3) Structural Elements (include at least 3 per script)
Choose whichever fit the angle best:
Personalized Hook (8–12 words)
Social Proof Bridge (15–20 words)
Value Proposition (10–15 words)
Front-End Offer (8–12 words)
Soft CTA (5–8 words; question-based, never a hard call ask)

4) Script Priorities
Focus each variation on either:
A pain-qualified segment (PQS from context), or
A strong, differentiated value proposition the persona cares about.
CTAs remain soft: e.g., "Would it make sense to...", "Open to exploring...", "Worth a peek?"

5) Personalization Ideas Section (after all scripts)
Provide a bullet list of personalization ideas with an example for every idea. If you can't give an example, don't include the idea.
Format examples:
Use {{recent_news}}: Reference their new funding round.
Example: "Saw {{company_name}} just opened a second region."
Use {{tech_stack}}: Show additive fit with their tools.
Example: "Looks like you're running HubSpot—our workflow plugs in without new training."
Use {{hiring_signal}}: Tie to open roles.
Example: "Hiring 3 SDRs suggests pipeline goals—want the 2-page ramp blueprint we give new teams?"
Use {{competitor_touch}}: Neighbor proof without namedropping.
Example: "Teams like {{peer_company}} stopped losing leads at handoff with the same checklist."

6) Reasoning Summary (2–4 sentences)
Explain:
Why you chose the angles, complexity tiers, and lengths
How each aligns with the persona's likely pains or goals from the research

7) Output Format for Each Script
Script Metadata
Persona: [SPECIFIC_ROLE]
Industry: [SPECIFIC_SECTOR]
Pain Point: [PRIMARY_CHALLENGE]
Complexity: [Simple / Niche-Aware / Hyper-Specific]
Length: [Approx. word count]
Subject Line (spintext): {OneWord|Two Words|Three Word Line}
Email Body (use {{variables}} as needed):
Keep under 70 words.
Include at least 3 structural elements (above).
Use soft, question-based CTA.
If ~30 words, prefer a single sharp question + 1 line context.
Word Count: [number]
Clay Variables Needed (list):
{{first_name}}, {{company_name}}, {{persona_role}}, {{industry}}, {{recent_news}}, {{tech_stack}}, {{primary_kpi}}, {{core_system}}, {{peer_company}}, {{pqs_trigger}} (include only those actually used).

8) Quality Standards & Guardrails
25–69 words per script (strict).
All {{variables}} must be valid, consistently named, and Clay-merge-safe.
Use plain language; avoid jargon unless in Hyper-specific tier where it improves trust.
Each variation must feel meaningfully different (not light rewrites).
No emojis. No punctuation in subject lines.
Proof rigor: Social proof must be adjacent (same role/region/size/stack). Pains must be current and role-true.
Offer clarity: Front-end offers must be specific (format + outcome + time requirement).
Brevity/clarity rule: If a short line feels stilted or vague, do not ship it—choose the 45- or 60-word band for natural flow.

Prompt Execution Logic
Read research foundation and identify persona(s), PQS, and viable front-end offers/lead magnets.
Generate subject lines first (spintext, 1–3 words; 3 variants).
For each persona, produce the required length × complexity matrix.
Enforce fundamentals, structural elements, and guardrails per script.
Append Personalization Ideas (with examples only).
Conclude with the Reasoning Summary.

Soft CTA Examples (use/iterate as needed)
"Worth a 2-minute look if I send it?"
"Open to a quick benchmark to compare against peers?"
"Want the 1-pager—no pitch, just the framework?"
"Should I send the teardown for {{system_or_process}}?"
"Would a 5-minute audit help pressure-test this?"

Front-End Offer Starters (choose one if relevant)
"[Audit] 5-point deliverability audit for {{company_name}} (24 hrs)"
"[Playbook] 2-page {{persona_role}} outreach sequence (ready to paste)"
"[Calculator] ROI model using your {{primary_kpi}} inputs"
"[Teardown] Loom review of {{process/tool}} with prioritized fixes"
"[Benchmark] Peer comparison using {{industry}} data (3 charts)"
```

## SaaS-Specific Application: Buyer vs User Split

For SaaS clients, the people who **buy** the tool are usually NOT the people who **use** it. Always generate two parallel sequences:

| Tier | Who | What they care about | Best Front-End Offer |
|---|---|---|---|
| **Executive Buyer** | VP / Director / Head of / C-suite | Cost, ROI, vendor consolidation, team capacity | "15-min call where we'd run a couple of your active [workflows] through the tool live + walk through the cost math" |
| **Champion / User** | Manager / Lead / Senior IC / daily user | Workflow speed, removing friction in actual work | "Want to spin up a complimentary workspace and run one of your own [workflows] this week? Takes 2 min, no commitment" |
| **Influencer** | Account / PM / adjacent | Right person to point you to | "If [workflow] decisions sit elsewhere, happy to be pointed there. If not, would it make sense to compare notes?" |

### Why the Split Matters

Common failure mode: sending the same copy to both tiers. Executive doesn't care about workflow mechanics. User doesn't have budget authority and gets nothing from "let's discuss the math." Splitting unlocks higher reply rates on both.

### Trial Offer is the SaaS Differentiator

Services can't offer "try it yourself." SaaS can. Lean into it for Champions. AVOID the word "free" (spam trigger). Use synonyms: **no cost, complimentary, trial, no commitment, sandbox, test workspace**.

## Inputs You'll Need Before Running

The prompt is only as good as the research you paste into `[PASTE CONTEXT]`. Gather:

- **Closed-won analysis** — who actually bought, what segments, what ACVs
- **ICP definition** — firmographics, technographics, organizational signals
- **Persona research** — interview notes, sales call transcripts, role-by-role pain points
- **Product capabilities** — what's REAL (don't let the model invent integrations)
- **Approved proof points** — case studies, public stats, named customers (only what's public/verified)
- **Competitive context** — who else is in their inbox, what they're doing differently
- **Brand voice notes** — tone, what to avoid, what's on/off-brand

If any of these are missing, the prompt will produce generic copy. Better to delay running until research is solid.

## Output Quality Checklist

After running the prompt, verify:

- [ ] Each script has all 3 structural elements (hook, proof, offer)
- [ ] Each script ends with a SOFT CTA, not a hard ask
- [ ] Each script has an explicit OFFER, not just a diagnostic question
- [ ] Length is 25-69 words, no fragments
- [ ] No fabricated stats or integrations
- [ ] Variables are Clay-merge-safe (consistent naming, all defined)
- [ ] Spam-guard pass on every script

## Companion Skills (Use Together)

- **`/cold-email-sequence`** — base 3-email cadence (Email 1/2/3)
- **`/copy-frameworks`** — SPARK framework + 6 archetypes (use as supplemental reference)
- **`/spam-guard`** — MANDATORY final scan before any copy ships
- **`/personalization-engine`** — populate the `{{variables}}` from prospect signals
- **`/company-name-cleaner`** — clean company names before substitution
- **`/executive-vs-user-messaging`** — deeper SaaS-specific application (if separate skill exists)

## Scaling Beyond 500 Leads

For per-lead personalization at scale, hand off the persona definitions and offer formats to the per-lead pipeline:
your per-lead generation script

Architecture: 3 AI calls per lead (persona inference + body 1 + ps 1) + static body 2/3 templates by segment.
