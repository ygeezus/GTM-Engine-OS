# Anthropic prompt-engineering best practices (distilled)

Source: Anthropic's official "Prompting best practices" page for current models
(Claude Opus 4.x / Sonnet 5 / Fable 5 line):
https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices

Read this when a rewrite needs the full detail behind a technique referenced in SKILL.md.

## General principles

**Be clear and direct.** Current models follow explicit instructions precisely. Being
specific about the desired output improves results. If you want "above and beyond"
behavior, ask for it — models no longer over-deliver by default. Golden rule: show the
prompt to a colleague with minimal context; if they'd be confused, so will the model.
Provide instructions as numbered steps when order or completeness matters.

**Add context / motivation.** Explaining *why* a behavior matters lets the model
generalize to unspecified cases. This is often higher-leverage than adding another rule.

**Use examples (few-shot).** One of the most reliable ways to steer format, tone, and
structure. Make examples relevant (mirror the real case), diverse (cover edge cases,
vary enough that the model doesn't latch onto an unintended pattern), and structured
(wrap in `<example>` / `<examples>` tags). Include 3-5. Current models pay very close
attention to details in examples — every example must model wanted behavior.

**Structure with XML tags.** Wrap distinct content types in their own tags
(`<instructions>`, `<context>`, `<input>`, `<example>`) so the model never mistakes data
for instructions. Use consistent tag names; nest when there's natural hierarchy.

**Give a role.** A single sentence in the system prompt focusing the model's lens,
tone, and priorities makes a measurable difference.

**Long-context ordering.** For 20k+ token inputs, put the long data near the *top*,
above the query/instructions/examples. Queries at the end can improve quality notably on
complex multi-doc inputs. Wrap each document in `<document>` with `<document_content>`
and `<source>` subtags. For long documents, ask the model to pull relevant quotes first.

## Output and formatting

**Tell it what to do, not what to avoid.** "Write in flowing prose paragraphs" beats
"don't use markdown." Use XML format indicators to name the wanted format. Match the
prompt's own style to the desired output style (a bullet-heavy prompt yields bullet-heavy
output; prose yields prose).

**Define meaning, not just shape.** A schema / structured-output setting enforces the
JSON shape. The prompt must still define what each field *means* and how a good value is
selected (tier definitions, confidence anchors, length).

**Concise by default.** Current models are more direct and less verbose; they may skip
summaries after tool calls. If you want a recap or more visibility, ask for it.

## Tool use (agentic)

- Be explicit when you want action: "implement the change," not "can you suggest
  changes" — otherwise the model may only advise.
- Encourage parallel tool calls for independent operations to boost speed; tell it to go
  sequential when calls depend on each other.
- **Do not over-MUST.** Opus 4.5/4.6+ are highly responsive to the system prompt and
  will *over-trigger* on aggressive language. Replace "CRITICAL: you MUST use this tool
  when…" with plain "Use this tool when…". Dial back anti-laziness prompting written for
  older models.
- For irreversible/destructive/shared-system actions, instruct the model to confirm first.

## Thinking / reasoning

- Current models use adaptive thinking (the model decides when/how much to reason);
  depth is controlled by the `effort` parameter, not `budget_tokens` (which errors on the
  newest models).
- Prefer general guidance ("reason through this carefully") over hand-written step lists;
  the model's own reasoning often exceeds a prescribed plan.
- For strict-JSON classifiers at low temperature, do NOT invite open-ended
  chain-of-thought — it breaks output shape and adds cost. Use an ordered decision
  procedure + a short `reason` field instead.
- Ask the model to self-check against criteria before finishing for math/code.
- When thinking is off, some models are sensitive to the literal word "think"; consider
  "consider," "evaluate," or "reason through."

## Agentic / long-horizon

- Use structured formats (JSON) for state data, freeform notes for progress.
- Emphasize incremental progress; have the model track state (git, a tests file).
- Provide verification tools so the model can check its own work on long autonomous runs.

## Overeagerness / overengineering

Newer models tend to add unrequested files, abstractions, and "improvements." If you
want minimal, focused changes, say so explicitly: only make requested or clearly
necessary changes; don't add features, defensive code, or docs beyond scope.

## Migration reminders (older prompts -> current models)

1. Be specific about desired behavior and depth (no more free over-delivery).
2. Add quality/detail modifiers when you want richer output.
3. Request interactive/visual features explicitly.
4. Move thinking control to `effort` / adaptive thinking.
5. Prefilled assistant responses on the last turn are unsupported on the newest models —
   don't rely on prefill; use explicit output-format instructions instead.
6. Tune down anti-laziness and aggressive tool language to avoid over-triggering.

## Quick mapping: community "6-box" template vs official techniques

A popular community template lists Role / Task / Context / Reasoning / Stop conditions /
Output. It overlaps the official guidance but is tuned for big *generative* tasks. When
refining, keep Role, Context (+ the official "why"), Task, and Output — and add the
official **few-shot examples** block the 6-box template omits. Drop or compress the
"Reasoning" and elaborate "Stop conditions" boxes for strict-JSON classifiers, where
free reasoning and verbose gating are anti-patterns.
