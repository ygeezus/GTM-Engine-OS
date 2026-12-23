# Agents

A team of agents, each with one job. Every agent file says when it starts, what it reads, what it returns, who gets the result, and what it must never do.

```mermaid
flowchart LR
    P["Person<br/>goals and approvals"] <--> D["Direction"]
    D --> L["Pipeline"] --> V["Conversations"] --> R["Revenue operations"]
    C["Creative"] --> L
    C --> V
    R -->|"what we learned"| D
```

## The team

### Direction
Set the goal, learn from results and check the work.

- [**Chief of staff**](direction/chief-of-staff.md): Turn goals into tasks, send each one to the right agent, and show a person what needs a decision.
- [**Win/loss analyst**](direction/win-loss-analyst.md): Explain why customers buy, and turn it into rules other agents can use.
- [**Reviewer**](direction/reviewer.md): Find the reason this should not ship.

### Pipeline
Find the right accounts and start conversations.

- [**List builder**](pipeline/list-builder.md): Produce a clean list of the right companies and people.
- [**Research agent**](pipeline/research-agent.md): Answer one question well, with evidence.
- [**Signal scout**](pipeline/signal-scout.md): Answer "who should we talk to this week, and why?"
- [**Message writer**](pipeline/message-writer.md): Write a message the buyer would want to receive.
- [**Campaign operator**](pipeline/campaign-operator.md): Launch the approved campaign exactly as approved.
- [**Event agent**](pipeline/event-agent.md): Fill the calendar before the event, and keep every promise after it.

### Conversations
Answer people, book time and keep promises.

- [**AI reply agent**](conversations/ai-reply-agent.md): Make sure nobody who raises a hand is left waiting.
- [**Inbound agent**](conversations/inbound-agent.md): Get good inbound leads to the right person fast, and help everyone else kindly.
- [**Meeting agent**](conversations/meeting-agent.md): Turn "yes" into a meeting that happens and is worth it.
- [**Follow-up agent**](conversations/follow-up-agent.md): Keep every promise, and bring back conversations worth having.

### Creative
Make things that help a buyer picture the result.

- [**Creative studio**](creative/creative-studio.md): Show instead of tell.
- [**Content agent**](creative/content-agent.md): Make the ideas in sales calls useful to people who have not met us.

### Revenue operations
Keep records, deals, customers and systems healthy.

- [**CRM steward**](revenue-operations/crm-steward.md): Make the CRM something people can trust.
- [**Deal coach**](revenue-operations/deal-coach.md): Help reps see risk early.
- [**Expansion agent**](revenue-operations/expansion-agent.md): Notice when a customer is ready for more, or is slipping away.
- [**Deliverability agent**](revenue-operations/deliverability-agent.md): Keep email arriving.
- [**Reliability watch**](revenue-operations/reliability-watch.md): Notice a broken system before a rep does.

## Agent, skill or automation?
| | What it is | Example |
|---|---|---|
| **Skill** | How to do one thing well | Verify an email list |
| **Agent** | A role that uses skills and makes choices | List builder |
| **Automation** | A fixed process on a schedule or event | Nightly CRM audit |

Use the simplest one that works. Many jobs need only a skill.

## Rules for the team
1. **One job each.** Add an agent only when no existing one can do the work.
2. **One brief for everyone.** All agents read the same company facts.
3. **Pass files, not memories.** A handoff names the file, its state and the open questions.
4. **Put limits in code.** Sending, spending and deleting should be impossible without approval, not only discouraged.
5. **The maker does not check its own work.**

## Set up the team in order
1. Write the [company brief](../company/README.md).
2. Start with one agent on one real task, and review every result. The [AI reply agent](conversations/ai-reply-agent.md) is a good first choice, because people are already waiting.
3. Save the steps that worked as a skill.
4. Add a second agent with a clear handoff.
5. Automate only after it works by hand. See [automations](automations.md).
6. Review the team often. Remove what nobody uses.

## Use them
Copy a file into your coding agent's agents folder (for Claude Code, `.claude/agents/`), or paste it as the instructions for a new assistant. They are role guides. The working code behind several of them is in [`systems/`](../systems/README.md).
