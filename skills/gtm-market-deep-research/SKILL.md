---
name: gtm-market-deep-research
description: "Run a deep market-intelligence research pass on how a specific industry/segment adopts a category of tooling, and convert the findings into cold-outreach angles + pain-point targeting for a product launch. Use when the user wants market research to ground campaign copy, asks to \"deep research this market/segment\", wants to understand how companies use a tool category (AI creative gen, MCP, agents, etc.), needs pain points and use-cases per persona before writing outreach, or is planning an enterprise-trial / pilot launch and needs the winning angles. Produces a cited market report PLUS a persona×pain×angle matrix ready to feed a campaign builder. Engine-agnostic: runs via the web-enabled /deep-research skill or Azure o3-deep-research."
---

# GTM Market Deep Research

Turn a broad market question into (a) a cited market-intelligence report and (b) a
persona × pain × angle matrix you can hand straight to a copy/campaign builder. This
exists because cold-email copy only wins when it opens on a **named, quantified,
recurring pain phrased as a question** (the copy rule: recurring pain →
weekly-firing trigger → concrete low-friction CTA). Generic market research produces
generic copy. This skill forces the research to surface quotable, segment-specific,
weekly-firing pains so the launch copy has something real to say.

## When to use

Run this BEFORE writing launch copy whenever you're entering a market/segment you
haven't already reverse-engineered from campaign data. Skip it if you already have
performance data telling you which angles win (then use `/winning-copy-extraction`).

## Inputs to gather first

Ask the user (or infer from context) and record these before building the prompt:
- **PRODUCT** — what's launching, in one paragraph (what it does, how it's delivered:
  API/MCP/app, and the agentic/workflow angle if any).
- **LAUNCH OFFER** — the go-to-market wrapper (e.g. "complimentary enterprise trial /
  pilot studio", mirroring a prior winning motion).
- **TARGET SEGMENTS** — the markets and the buyer personas inside them.
- **TOOL CATEGORY** — the category of tooling whose adoption you're researching.
- **KNOWN NON-PAINS** — anything the user believes is NOT actually a pain (so the
  research tests it rather than assuming it).

## How to run

1. **Build the research prompt.** Fill `references/deep-research-prompt-template.md`
   with the inputs above. Do not write a makeshift prompt — start from the template so
   every run asks for the same structured output. If the template needs improving, run
   it through the `prompt-and-skill-refiner` skill first.
2. **Pick the engine and run it:**
   - **Web-grounded now (default):** invoke the `/market-research` skill with the filled
     prompt as its argument. This produces a live-cited report.
   - **Azure o3-deep-research (scale/repeatable):** POST the filled prompt to the Azure
     Responses/Agents API using the `o3-deep-research` deployment + a Grounding-with-Bing
     connection. See `references/azure-deep-research.md` for the exact call and the
     one-time deployment steps. If `o3-deep-research` returns `DeploymentNotFound`, it is
     not deployed yet — fall back to `/market-research` and tell the user.
3. **Save the report** to the campaign's folder as `deep_research_report.md`.
4. **Extract the matrix.** Produce `angle_matrix.md` — the Part B table below — as the
   handoff artifact to the copy/campaign builder.
5. **Recommend arms.** Rank the angles to A/B test, tied to trigger frequency + pain
   specificity, and note which persona each maps to.

## Output contract

The research must return three parts, in this order:

- **Part A — Market intelligence report** (cited prose): how the segments produce
  content today, the tool/workflow landscape, the MCP/agent adoption state, the real
  build-vs-buy economics, use-cases by segment, pains/needs/triggers, and the value of
  adopting the product. Every non-obvious claim carries a source.
- **Part B — Persona × pain × angle matrix** (table): one row per persona. Columns:
  `persona | named recurring pain (as a question) | trigger frequency (weekly/episodic)
  | MCP/product value | enterprise-trial hook | 2 example opener lines`.
- **Part C — Ranked angle recommendations**: which arms to test at launch, why, and the
  persona/segment each targets.

Reject any report that returns only Part A — the matrix is the point.

## Quality bar (reject and re-run if violated)

- Pains must be **specific and quantified** ("teams wire up 3-4 model APIs and maintain
  the glue" ✓; "creative is hard" ✗).
- Each pain must be tagged **weekly-firing or episodic** — episodic pains miss the copy
  window and get demoted.
- Opener lines must obey the copy law: recurring pain as a question, no feature-led
  hype, soft concrete CTA.
- Test the user's KNOWN NON-PAINS explicitly — say whether the evidence supports or
  refutes them.

See `references/deep-research-prompt-template.md` for the full parameterized prompt and
`references/azure-deep-research.md` for the Azure engine.
