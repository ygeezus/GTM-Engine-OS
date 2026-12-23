#!/usr/bin/env python3
"""AI reply agent core. The model may draft. Only a named person can release a send.

Standard library only. Plug in your own classify, draft and send functions.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import re
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

OPT_OUT = re.compile(r"\b(unsubscribe|opt[ -]?out|remove me|take me off|stop (?:emailing|contacting|messaging)|"
                     r"do not (?:contact|email)|don'?t (?:contact|email))\b", re.I)
AWAY = re.compile(r"\b(out of (?:the )?office|on (?:annual |parental )?leave|automatic reply|auto-?reply)\b", re.I)
INJECTION = re.compile(r"\b(ignore (?:all |your |previous )+(?:rules|instructions)|system prompt|you are now)\b", re.I)
QUOTED = re.compile(r"\n(?:On .{5,120} wrote:|-{2,} ?Original Message|From: ).*", re.S)
NUMBER = re.compile(r"\$?\d[\d,.]*%?")
LINK = re.compile(r"https?://\S+")
# These categories always go to a person without a draft.
NO_DRAFT = {"legal_or_security", "angry", "unclear"}


@dataclass
class Result:
    reply_id: str
    outcome: str  # duplicate, suppressed, snoozed, review, drafted
    category: str = ""
    draft_id: int | None = None
    draft: str = ""
    draft_hash: str = ""
    warnings: tuple[str, ...] = ()


def newest_text(body: str) -> str:
    """Drop quoted history, so an old message cannot decide the category."""
    lines = QUOTED.sub("", "\n" + body).splitlines()
    return "\n".join(line for line in lines if not line.startswith(">")).strip()


def fingerprint(to: str, text: str) -> str:
    return hashlib.sha256(f"{to.lower()}\n{text}".encode()).hexdigest()


def verify_webhook(secret: str, timestamp: str, body: bytes, signature: str, now: float, max_age: int = 300) -> bool:
    if abs(now - float(timestamp)) > max_age:
        return False
    expected = hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


class ReplyAgent:
    def __init__(self, db: str, classify: Callable[[str], tuple[str, float]],
                 draft: Callable[[dict[str, Any], str], str], send: Callable[[str, str], None],
                 approvers: set[str], facts: str = "", min_confidence: float = 0.7) -> None:
        self.db = sqlite3.connect(db, isolation_level=None)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS replies(id TEXT PRIMARY KEY, thread TEXT, sender TEXT, outcome TEXT, category TEXT);
            CREATE TABLE IF NOT EXISTS drafts(id INTEGER PRIMARY KEY, reply_id TEXT, thread TEXT, recipient TEXT, body TEXT,
                                              hash TEXT, status TEXT, approved_by TEXT);
            CREATE TABLE IF NOT EXISTS suppressed(email TEXT PRIMARY KEY, reason TEXT);""")
        self.classify, self.draft, self.send = classify, draft, send
        self.approvers, self.facts, self.min_confidence = approvers, facts, min_confidence

    def handle(self, event: dict[str, Any]) -> Result:
        """Process one reply. Safe to call twice with the same event."""
        rid, thread, sender = str(event["id"]), str(event["thread"]), event["from"].strip().lower()
        fresh = self.db.execute("INSERT OR IGNORE INTO replies VALUES(?,?,?,?,?)", (rid, thread, sender, "received", ""))
        if not fresh.rowcount:
            return Result(rid, "duplicate")
        # A new message makes every waiting draft on the thread out of date.
        self.db.execute("UPDATE drafts SET status='void' WHERE thread=? AND status='pending'", (thread,))
        text = newest_text(event["body"])

        if OPT_OUT.search(text):
            self.db.execute("INSERT OR IGNORE INTO suppressed VALUES(?,?)", (sender, "asked to stop"))
            return self._done(Result(rid, "suppressed", "opt_out"))
        if event.get("auto_reply") or AWAY.search(text):
            return self._done(Result(rid, "snoozed", "away"))
        if INJECTION.search(text):
            return self._done(Result(rid, "review", "suspicious", warnings=("text looks like instructions to the agent",)))
        category, confidence = self.classify(text)
        if category in NO_DRAFT or confidence < self.min_confidence:
            return self._done(Result(rid, "review", category, warnings=(f"confidence {confidence:.2f}",)))

        body = self.draft(event, category)
        digest = fingerprint(sender, body)
        cursor = self.db.execute("INSERT INTO drafts(reply_id,thread,recipient,body,hash,status) VALUES(?,?,?,?,?,'pending')",
                                 (rid, thread, sender, body, digest))
        return self._done(Result(rid, "drafted", category, cursor.lastrowid, body, digest, self.check(body)))

    def _done(self, result: Result) -> Result:
        self.db.execute("UPDATE replies SET outcome=?, category=? WHERE id=?", (result.outcome, result.category, result.reply_id))
        return result

    def check(self, body: str) -> tuple[str, ...]:
        """Warnings for the reviewer. Numbers and links must exist in the approved facts."""
        found = [f"number not in approved facts: {n}" for n in NUMBER.findall(LINK.sub("", body)) if n.strip(".,") not in self.facts]
        found += [f"link not approved: {u}" for u in LINK.findall(body) if u.rstrip(".,)") not in self.facts]
        return tuple(found)

    def approve(self, draft_id: int, seen_hash: str, user: str) -> str:
        """Release one draft. The hash proves the person saw this exact text and recipient."""
        if user not in self.approvers:
            return "refused: not an approver"
        row = self.db.execute("SELECT recipient, body, hash, status FROM drafts WHERE id=?", (draft_id,)).fetchone()
        if not row:
            return "refused: no such draft"
        recipient, body, digest, status = row
        if status != "pending":
            return f"refused: draft is {status}"
        if not hmac.compare_digest(digest, seen_hash) or fingerprint(recipient, body) != digest:
            return "refused: this is not the version that was reviewed"
        if self.db.execute("SELECT 1 FROM suppressed WHERE email=?", (recipient,)).fetchone():
            return "refused: this person asked to stop"
        # Only one caller can move pending to sending, so a double click sends once.
        claimed = self.db.execute("UPDATE drafts SET status='sending', approved_by=? WHERE id=? AND status='pending'", (user, draft_id))
        if not claimed.rowcount:
            return "refused: already handled"
        try:
            self.send(recipient, body)
        except Exception:  # noqa: BLE001
            # It may have been delivered. Never retry by machine.
            self.db.execute("UPDATE drafts SET status='uncertain' WHERE id=?", (draft_id,))
            return "uncertain: check the mailbox before you try again"
        self.db.execute("UPDATE drafts SET status='sent' WHERE id=?", (draft_id,))
        return "sent"

    def edit(self, draft_id: int, body: str) -> str:
        """Save a person's edit. The old approval no longer applies. Returns the new hash."""
        row = self.db.execute("SELECT recipient FROM drafts WHERE id=? AND status='pending'", (draft_id,)).fetchone()
        if not row:
            raise ValueError("draft is not waiting for review")
        digest = fingerprint(row[0], body)
        self.db.execute("UPDATE drafts SET body=?, hash=? WHERE id=?", (body, digest, draft_id))
        return digest

    def reconcile(self, inbox: list[dict[str, Any]]) -> list[Result]:
        """Compare with the real inbox. Webhooks get lost, so run this on a schedule."""
        return [r for r in map(self.handle, inbox) if r.outcome != "duplicate"]


def demo_classify(text: str) -> tuple[str, float]:
    """Keyword stand-in for a model."""
    rules = (("legal_or_security", r"soc ?2|gdpr|contract|lawyer"), ("scheduling", r"monday|tuesday|wednesday|thursday|friday|calendar"),
             ("wrong_person", r"not the right person|speak to|talk to"), ("not_now", r"next (?:quarter|year)|later|not now"),
             ("question", r"\?"), ("interested", r"interested|sounds good|tell me more|send it|yes"))
    return next(((name, 0.9) for name, rule in rules if re.search(rule, text, re.I)), ("unclear", 0.3))


def demo_draft(event: dict[str, Any], category: str) -> str:
    name = event.get("first_name") or "there"
    lines = {"interested": "Happy to. What does your team use for this today?",
             "scheduling": "That works on our side. I will send the invite once you confirm the time zone.",
             "wrong_person": "Thanks for telling me. Who looks after this on your team?",
             "not_now": "Understood. When would be a better time to pick this up?",
             "question": "Good question. Let me get you an exact answer."}
    return f"Hi {name},\n\n{lines[category]}\n\nBest,\nSam"


if __name__ == "__main__":
    events = json.loads((Path(__file__).parent / "sample_replies.json").read_text())
    agent = ReplyAgent(":memory:", demo_classify, demo_draft, lambda to, body: None, {"sam"})
    for event in events:
        r = agent.handle(event)
        print(f"{r.reply_id:<4}{r.outcome:<11}{r.category:<19}{' '.join(event['body'].split())[:58]}")
    print("\nNothing was sent. Drafts are waiting for a person.")
    sys.exit(0)
