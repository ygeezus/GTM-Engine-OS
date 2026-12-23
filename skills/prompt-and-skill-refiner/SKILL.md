---
name: prompt-and-skill-refiner
description: Improve, clean up, and make directive any prompt, system prompt, or SKILL.md by applying Anthropic's official prompt-engineering best practices (role, context/motivation, XML structure, ordered instructions, output spec, few-shot examples, positive framing). Use whenever the user pastes a prompt or skill and wants it reviewed, optimized, rewritten, "made more directive," "cleaned up," "tightened," or debugged for poor/inconsistent/inflated outputs; whenever they ask why a prompt gives bad or vague results; or before shipping a new prompt or skill in Claude Code. Trigger even if the user never says "prompt engineering" — any request to make an instruction set clearer, cleaner, or better understood by the model counts.
---

# Prompt & Skill Refiner

Turn a vague or messy prompt/skill into a clean, directive one using Anthropic's
best practices. The most common reason an LLM produces "terrible" output is not that
the model is weak — it's that the prompt never told the model *what it is, what it is
doing, or what a good answer looks like*. This skill fixes that systematically.

## Core belief

A good prompt reads like instructions to a brilliant but brand-new colleague who has
zero context on your norms. If a stranger couldn't follow it without asking questions,
the model can't either. Everything below serves that test.

## Workflow

Follow these steps in order.

1. **Identify the artifact and the task type.** Is this a system prompt, a one-shot
   user prompt, or a `SKILL.md`? Then classify the *task* — this changes which
   techniques apply (see "Task-type adaptations" below):
   - **Classifier / extractor** (scores, labels, structured JSON, one row at a time)
   - **Generative** (write a plan, doc, email, analysis)
   - **Agentic** (uses tools, multi-step, runs in a loop)
2. **Diagnose against the checklist.** Run the artifact through the Diagnostic
   Checklist below and name every gap. Be specific: quote the weak line and say what's
   missing or wrong.
3. **Rewrite.** Produce a clean version built from the Anatomy blocks, applying the
   task-type adaptations. Preserve the user's actual intent and domain facts — do not
   invent requirements. Mark anything you inferred as `[VERIFY]`.
4. **Explain the changes briefly.** Give a short before/after rationale tied to a
   principle ("added a role so the model knows what lens to use," "made `low` the
   default tier so it stops inflating"). Keep it tight — the rewrite is the deliverable,
   not the essay.
5. **Offer to test** (for skills/classifiers): suggest 2-3 realistic test inputs and,
   if the user wants, run them to check the rewrite behaves.

For deep detail on any technique, read `references/anthropic-best-practices.md`.

## The Anatomy of a directive prompt

Build every rewrite from these blocks. Not all are needed for every task, but a prompt
missing the ones its task needs will underperform. Use XML tags to separate them so the
model never confuses instructions with data.

- **Role** — one line telling the model what it is and what lens to use. ("You are a
  precise B2B qualification analyst.") Sets tone, priorities, and default behavior.
- **Context + motivation** — the situation AND *why* it matters. Explaining the stakes
  ("an inflated tier wastes rep time downstream, so when unsure, tier down") lets the
  model generalize to cases you didn't enumerate. This is higher-leverage than adding
  more rules.
- **Task / instructions** — what to do, as an *ordered* numbered procedure when
  sequence or completeness matters. Ambiguity here is the #1 cause of inconsistent output.
- **Input** — the variable data, wrapped in its own XML tag (`<input>`, `<document>`),
  placed near the *top* for long inputs (20k+ tokens), with the instruction/query after it.
- **Output spec** — the exact shape and semantics of a good answer. A schema enforces
  *shape*; the prompt must still define *meaning* (what makes tier P1 vs low, what each
  field means, how long, what format).
- **Examples (few-shot)** — 3-5 short, diverse examples wrapped in `<example>` tags.
  This is the single most reliable steering tool and the most commonly missing block.
  Include the edge cases you keep getting wrong. Modern models copy example details
  closely, so every example must model behavior you actually want.

## Diagnostic Checklist

Score the artifact against each. Any "no" is a gap to fix.

- [ ] **Role present?** Does the model know what it is?
- [ ] **Context + the "why"?** Does it know the situation and what's at stake?
- [ ] **Instructions ordered and unambiguous?** Could a stranger execute them the same
      way every time?
- [ ] **Output shape AND meaning defined?** Not just "return JSON" but what each field
      means and how a good value is chosen.
- [ ] **Examples included?** Especially for the hard/edge cases.
- [ ] **Positive framing?** Rules say what to *do*, not just what to avoid.
- [ ] **Input separated from instructions?** Via XML tags, not run together.
- [ ] **A sensible default for thin/ambiguous input?** (Classifiers especially — see
      "default-down" below.)
- [ ] **Free of notes-to-self?** No engineer commentary, TODOs, or "this won't fire"
      meta-text the model has to wade through.
- [ ] **Right intensity?** Not a wall of CRITICAL/MUST (over-steering) and not so vague
      the model has to guess.

## Anti-patterns and their fixes

- **Vague ask, no role/context** ("build a launch plan"). → Add role + context + why.
  The model has nothing to anchor on and outputs generic filler.
- **Negative-only rules** ("do not inflate tiers," "don't be verbose"). → Restate as
  positive directives ("default to `low`; promote only with a cited signal"; "write in
  flowing prose paragraphs"). Models follow "do X" far more reliably than "don't do Y."
- **Buried single-line rule doing heavy lifting.** → Promote it to its own block, give
  it a default, and back it with an example. (A lone "cap thin shops at low" gets
  ignored; a default + example enforces it.)
- **No examples.** → Add 3-5, including the failure cases. Highest-leverage fix.
- **Notes-to-self / meta-commentary in the prompt** ("this field won't fire — that's
  expected"). → Delete. The model needs directives, not your reasoning about the data.
- **Output shape without semantics** ("return tier P1-low"). → Define what each tier
  *means* and the evidence required to earn it.
- **Wall of MUST/CRITICAL/ALL-CAPS.** → Modern models follow normal instructions; heavy
  imperatives cause over-triggering and rigidity. Use plain "Use X when…" and reserve
  emphasis for the genuinely non-negotiable.
- **Unanchored subjective fields** (confidence, priority) with no rubric. → Anchor them
  ("0.8-1.0 = decision rests on explicit text; <0.5 = judgment call").

## Task-type adaptations

The blocks above are universal; the emphasis shifts by task.

**Classifier / extractor (high-volume, structured output):**
- Keep the role tight and conservative. State the cost of each error type so the model
  biases correctly ("a false promote is worse than a false hold").
- **Default-down:** define the safe default label/tier and require *positive evidence*
  (a cited fact from the input) to move off it. This kills the most common failure —
  inflation toward the middle tiers.
- Few-shot is mandatory here; include one example per tricky class.
- Do NOT invite free-form chain-of-thought when output is strict JSON at low
  temperature — it breaks the schema and adds cost. Compress reasoning into an ordered
  decision procedure plus a one-sentence `reason` field.
- Define a blank-field rule: absent data is neither a penalty nor a signal.

**Generative (plans, docs, emails, analysis):**
- Role + rich context + motivation carry the most weight.
- Specify output format and any stop conditions / completion criteria.
- Ask explicitly for the depth you want; modern models are concise by default and won't
  "go above and beyond" unless told to.
- Match your prompt's style to the desired output style (want prose? write the prompt in
  prose, not bullets).

**Agentic (tools, multi-step, loops):**
- Tell the model to *act*, not just suggest, when action is intended ("implement the
  change," not "you could change").
- Give explicit tool-use guidance and, if independent, encourage parallel tool calls.
- Avoid over-MUST language — current models over-trigger on aggressive tool instructions.
- For risky/irreversible actions, tell it to confirm first.
- For long tasks, tell it to track state and make incremental progress.

## Rewriting a SKILL.md specifically

When the artifact is a skill, also apply these:
- **Description is the trigger.** It must state *what it does* AND *when to use it*,
  and lean slightly pushy (models under-trigger skills). All "when to use" info lives in
  the description, not the body.
- **Imperative body.** Write instructions as commands. Explain *why* a step matters
  rather than stacking MUSTs.
- **Progressive disclosure.** Keep SKILL.md lean (aim <500 lines). Move deep reference
  material into `references/` files and point to them, so they load only when needed.
- **Concrete output template** if the skill produces a fixed artifact shape.
- **No surprises.** The skill's real behavior must match what its description implies.

## Example: diagnose → rewrite

**Before (user's line):** "Score the company. Return tier P1/P2/P3/low. Don't over-tier
thin companies."

**Diagnosis:** No role; no *why*; "don't over-tier" is negative-only and buried; no
default; no definition of what a tier means; no examples.

**After:**
```
<role>You are a conservative B2B qualification analyst.</role>
<why>An inflated tier wastes rep time downstream, so when evidence is thin, tier down.</why>
<procedure>
1. Start every company at `low`.
2. Promote above `low` ONLY when company_about states an explicit fact that meets the
   tier gate; put that fact in `signals`. No cited fact -> stays `low`.
</procedure>
<example>
Input: "AI company that optimizes business processes." (generic, no product named)
Output: {"tier":"low","reason":"Generic description, no concrete product surface","signals":["boilerplate about-text"]}
</example>
```
Same intent, but now the model knows what it is, why to be conservative, what "low"
defaults mean, and what a thin company looks like.
