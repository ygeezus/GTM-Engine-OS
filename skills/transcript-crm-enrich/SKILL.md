---
name: transcript-crm-enrich
description: "Turn a sales call transcript into structured CRM updates and a follow-up draft, with a quote behind every field. Use for: process this transcript, update the CRM from this call, draft the follow-up."
---
# Transcript to CRM

## Extract
Pain, desired outcome, current tool, timeline, budget, decision process, stakeholders, objections, competitors, next steps with owner and date.

For each field store the value, a **verbatim quote**, the speaker and a confidence level. No quote means `not discussed`. Never fill a gap with a guess.

## Update the CRM
1. Match the call to the right contact and deal. Ask if there is more than one match.
2. Show the proposed changes as `field: old -> new (quote)`.
3. Fill empty fields. Do not overwrite a rep's value without approval.
4. Leave stage and qualification to the rep.
5. Log one activity with the call's own timestamp, not the processing time.

## Follow-up
Draft, never send. Use what they said and what was promised. Keep it under 120 words.

## Rules
- Check speaker names. Transcripts often swap them.
- Your own rep's claims are not the buyer's needs.
