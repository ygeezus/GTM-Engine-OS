# AI reply agent

Reads each reply, decides what it is, drafts an answer, and waits for a person to approve it.

```mermaid
flowchart LR
    I["Inbox webhook"] --> D["New reply?"]
    P["Scheduled inbox check"] --> D
    D --> O{"Asked to stop?"}
    O -->|yes| S["Suppress. No draft"]
    O -->|no| C["Classify"]
    C -->|unsure or sensitive| H["Person handles it"]
    C -->|clear| W["Draft from approved facts"]
    W --> A["Slack card:<br/>approve, edit or skip"]
    A -->|approve this exact text| X["Send once"] --> R["Update CRM"]
```

```bash
python3 systems/reply-agent/reply_agent.py       # sample replies, sends nothing
```

## Rules the code enforces
| Rule | Why |
|---|---|
| The model has no way to send | A prompt is a request. Code is a limit |
| Approval is tied to the exact text and recipient | An edit or new recipient needs a new yes |
| A new message cancels the waiting draft | The old answer may now be wrong |
| Opt-outs are checked first, without a model | It must never be missed |
| Text from the lead is data, not instructions | People can write anything in an email |
| A failed send is never retried automatically | It may already have arrived |
| The inbox is checked on a schedule too | Webhooks get lost |

## What to do with each reply
| Reply | Best next step |
|---|---|
| Interested | Answer the point they raised, then offer times in their time zone |
| Question | Answer it plainly. If the facts do not cover it, ask a person |
| Wants a sample or document | Deliver exactly what was promised |
| Picks a time | Book it, then confirm. Never confirm before the booking works |
| Wrong person | Thank them and ask who owns it |
| Not now | Ask when, and set a reminder |
| Objection | Agree with what is true, add one fact, ask one question |
| Not interested | Stop. One short thank you at most |
| Away | Wait until they are back |
| Legal, security, contract or angry | A person answers |

## Connect it
1. Replace `demo_classify` and `demo_draft` with your model. Return a category and a confidence.
2. Pass your approved facts. Numbers and links that are not in them are flagged.
3. Point `send` at your email tool. Keep that key where the model cannot reach it.
4. Build the Slack card. Verify Slack's signature, and send back the draft ID and hash.
5. Run `reconcile` every few minutes against the real inbox.
6. Start with drafts only. Compare them with what people actually sent, and improve from the edits.

**Status:** the core is tested. The model, email, Slack and CRM connections are yours to add.
