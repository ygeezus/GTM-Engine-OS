# Deep-research prompt template (parameterized)

Fill every `{{PLACEHOLDER}}`. This is the exact prompt to pass to `/market-research` or
Azure `o3-deep-research`. Keep the XML structure — it separates the model's role and
instructions from the variable inputs so the model never treats context as data.

---

```
<role>
You are a B2B GTM market-intelligence analyst specializing in how technology companies
and agencies adopt {{TOOL_CATEGORY}}. You produce evidence-backed, quotable findings —
not generic summaries. When evidence is thin, you say so rather than filling space.
</role>

<context>
{{PRODUCT}}

Go-to-market: this launches as {{LAUNCH_OFFER}}. The research feeds cold-outreach copy,
and that copy only wins when it opens on a NAMED, QUANTIFIED, RECURRING pain phrased as
a question the reader answers in their head. Episodic pains (one-time events) miss the
outreach window and are near-useless. So your job is to surface pains and use-cases that
are specific, quantifiable, and recur weekly — per persona — that we can quote almost
verbatim in an opener.

Target segments and personas:
{{TARGET_SEGMENTS}}

The user believes these are NOT real pains (test them against evidence, don't assume):
{{KNOWN_NON_PAINS}}
</context>

<research_questions>
Answer each, with sources:
1. Content production today: how do these segments currently produce visual/creative
   content (product-embedded generation vs marketing/ad/social creative)? What tools,
   models, and workflows dominate (e.g. fal, Replicate, OpenAI, Midjourney, Stability,
   ElevenLabs, in-house)?
2. MCP + agent utilization: how are these companies adopting MCP and AI agents (Claude,
   Cursor, open-source agent frameworks) into real workflows? Where does programmatic
   media generation fit, and what is the current state of MCP adoption for creative/media?
3. Build-vs-buy economics: do they build their own generation pipelines or buy? What is
   the ACTUAL cost/pain — multi-model orchestration, infra maintenance, per-generation
   cost at scale, latency, quality/consistency, compliance/rights? Where is this pain
   real vs overstated?
4. Use-cases by segment: enumerate concrete, recurring use-cases per persona. Tag each
   as weekly-firing or episodic.
5. Pains, needs, and buying triggers: the specific quantified recurring pains and unmet
   needs per persona, and the events that trigger a buy.
6. Value of adopting {{PRODUCT_SHORT}}: what measurable value does it deliver vs the
   status quo, especially inside AI agent / MCP workflows?
7. Positioning: how do buyers evaluate this category, what messaging resonates, and what
   are the top objections?
</research_questions>

<output_spec>
Return three parts, in order:

PART A — Market intelligence report (cited prose) covering questions 1-7.

PART B — Persona x pain x angle matrix, as a markdown table with these columns:
persona | named recurring pain (as a question) | trigger frequency | product value | enterprise-trial hook | 2 example opener lines
One row per persona. Opener lines must obey the copy law (recurring pain as a question,
no feature hype, soft concrete CTA). Keep openers under 20 words.

PART C — Ranked angle recommendations: which arms to A/B test at launch, the persona each
targets, and why (tie the rationale to trigger frequency and pain specificity).
</output_spec>

<examples>
<example>
Part B row (shape to mirror):
| SaaS product/eng lead (CTO, VP-Eng) | "how many model APIs is your team wiring together and maintaining just to ship image/video features?" | weekly | one MCP call replaces the multi-model glue; drops into Claude/agent workflows | pilot: embed it in your stack for 30 days, no build | "quick one — how many gen-media APIs is your team maintaining right now?" / "what would your team ship if media generation was one MCP call instead of four vendors?" |
</example>
<example>
Part C row (shape to mirror):
1. "Multi-model glue" (SaaS eng leads) — weekly-firing, highly specific, maps to the
   #1 pain; lead arm. 2. "Marketing creative velocity" (growth leads) — weekly, strong.
   3. "Agency client-volume" (agency owners) — weekly. Demote "cost-per-generation" to a
   test arm: real only for high-volume AI-ops, episodic awareness for everyone else.
</example>
</examples>
```

---

## Notes for the operator
- For long inputs, the template keeps the query after the context — correct for the
  20k-token ordering rule.
- If a run returns only Part A, re-issue with: "You omitted Part B and Part C. Return the
  persona matrix and ranked angles now."
- Save the filled prompt alongside the report so the run is reproducible.
