---
name: reply-classifier
description: Classify and respond to cold email replies using PlusVibe MCP. Categorizes replies into 8 types (interested, OOO, unsubscribe, etc.), drafts context-aware responses for review. Use when user says "check replies", "classify responses", "handle inbox", "reply management", or "process campaign replies". NEVER auto-sends — all drafts shown for approval first.
---

# Reply Classifier

Classify incoming cold email replies and draft appropriate responses using PlusVibe MCP tools. All responses are drafted for human review — NEVER auto-sent.

## Workflow

### Step 1: Check Unread Replies
Use `get_unread_email_count` to see volume, then `get_emails` to pull actual reply content.

### Step 2: Classify Each Reply
Assign one of 8 categories:

| Category | Signal | Action |
|----------|--------|--------|
| **INTERESTED** | Wants to learn more, asks questions, requests demo/call | Draft personalized response, flag for immediate follow-up |
| **QUESTION_OBJECTION** | Has concerns, asks about pricing/timing/fit | Draft answer addressing specific objection |
| **NOT_INTERESTED** | Clear rejection, "not for us", "not now" | Update lead status, no reply needed |
| **OOO** | Auto-reply with return date | Note return date, schedule follow-up for return+1 day |
| **WRONG_PERSON** | "I don't handle this", "try someone else" | Draft polite redirect request asking for correct contact |
| **UNSUBSCRIBE** | "Remove me", "stop emailing" | Update status immediately, do NOT draft reply |
| **PENDING** | Ambiguous, needs human judgment | Flag for manual review with context |
| **ERROR** | Bounce, delivery failure | Log error, check email validity |

### Step 3: Draft Responses
For each reply that warrants a response (INTERESTED, QUESTION_OBJECTION, WRONG_PERSON, OOO):

**Critical rules:**
- NEVER auto-send. Always present draft for review first.
- Drafting a reply never means sending it. Never send, schedule or queue a prospect email until the user has seen the final copy and says 'send' in a separate message. 'Draft replies to send to X' is a drafting request.
- No links in any reply until prospect has engaged in back-and-forth conversation.
- Reference SPECIFIC details from their reply — not generic follow-up.
- If Friday evening or weekend, queue for Monday morning.
- Keep replies under 50 words — they already know the context.

### Step 4: Present for Review
Show all classifications and drafted responses in a summary table:

```
| # | From | Category | Confidence | Draft Response |
|---|------|----------|------------|----------------|
| 1 | john@co.com | INTERESTED | High | [draft] |
| 2 | jane@co.com | OOO (returns 4/15) | High | [queued] |
```

Wait for user approval before sending any response. Approval means the user saw the final copy and said "send" in a separate message. A request to draft is not approval.

### Step 5: Execute Approved Responses
After user approves (or edits):
- Use `reply_to_email` to send approved drafts
- Use `update_lead_status` to update classification
- Use `mark_email_read` to clear processed replies

## PlusVibe MCP Tools Used
- `get_unread_email_count` — check volume
- `get_emails` — pull reply content
- `reply_to_email` — send approved responses
- `update_lead_status` — update lead classification
- `mark_email_read` — mark as processed
- `find_lead_by_email` — look up lead details for context

## Response Templates

**INTERESTED:** "[First name], great to hear. [Address their specific question/interest]. Would [specific next step] work for you? Happy to [specific offer]."

**QUESTION_OBJECTION:** "[First name], good question. [Direct answer to their objection]. [One sentence of proof/context]. Want me to [specific next step]?"

**WRONG_PERSON:** "[First name], appreciate you letting me know. Who on your team handles [relevant function]? Happy to reach out to them directly."

**OOO:** No immediate reply. Queue follow-up for return date + 1 business day.

## Common Issues

**Low-confidence classification:**
When a reply is ambiguous (e.g., "interesting" with no clear next step), classify as PENDING and flag for human review. Don't guess.

**Thread context missing:**
Use `find_lead_by_email` to pull the original campaign context before drafting a reply. The response must reference what was originally sent.

**Multiple replies from same lead:**
Check thread history before responding. Don't send duplicate replies.
