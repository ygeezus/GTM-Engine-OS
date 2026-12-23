# Ongoing Client Management

Weekly and monthly rhythm for managing active client campaigns.

---

## Daily (15 min per client)

### Reply Management
- [ ] Check PlusVibe inbox for new replies (morning + afternoon)
- [ ] Classify replies:
  - **Positive** (interested, wants more info, asks question) → Route to client's meeting booker within 2 hours
  - **Negative** (not interested, unsubscribe) → Mark opted out, remove from sequence
  - **OOO** (auto-reply) → Note return date, re-engage after
  - **Wrong person** (redirects to someone else) → Research the referred person, add to campaign
  - **Objection** (interested but blocker) → Draft thoughtful reply, show client before sending
- [ ] Always draft PlusVibe replies first, show for client review before sending

### Health Monitoring
- Quick check on:
  - Bounces, which should stay close to none
  - Any spam complaints (must be 0)
  - Send volume on track

---

## Weekly (30 min per client)

### Performance Review (Every Monday)

Pull stats from PlusVibe for the past 7 days:

| Metric | Healthy | Warning | Critical |
|--------|---------|---------|----------|
| Bounces | Almost none | Rising | Pause |
| Replies | In line with history | Below history | Well below |
| Real interest | In line with history | Below history | None after the planned sample |
| Meetings booked | Tracking to goal | Behind pace | Zero |
| Spam complaints | 0 | Any | N/A — pause immediately |

### Weekly Actions
- [ ] Pull campaign stats
- [ ] Compare to previous week (trending up, flat, or down?)
- [ ] If reply rate declining: check list quality, copy freshness, sending patterns
- [ ] If meetings declining but replies stable: check reply handling speed + quality
- [ ] Prepare weekly summary for client (2-3 bullets: what happened, what's next)
- [ ] Send weekly update to client (Slack or email)

### Weekly Client Update Template
```
Week of [DATE] — [Client Name]

Sent: X | Replies: X (X%) | Positive: X | Meetings: X

What worked:
- [Top performing sequence/segment]

What we're adjusting:
- [Change being made and why]

Next week:
- [What's planned]
```

---

## Bi-Weekly (Every Other Week)

### Copy Refresh
- [ ] Review which email variants are performing best
- [ ] Retire underperforming variants after the planned sample
- [ ] Write 1-2 new variants to test
- [ ] Run new copy through `/spam-guard`
- [ ] Get client approval on new copy
- [ ] Rotate in new variants

### List Refresh
- [ ] Check remaining lead count in active campaigns
- [ ] If under 500 leads remaining: build next batch
- [ ] Run new Blitz API searches (same ICP, different date ranges or sub-segments)
- [ ] Enrich and verify new leads
- [ ] Score against ICP model
- [ ] Load into PlusVibe

---

## Monthly (60 min per client)

### Monthly Review Call (With Client)

Agenda:
1. **Results summary:** Total sends, replies, meetings, pipeline generated
2. **What's working:** Top performing segments, copy angles, signals
3. **What's not working:** Underperforming areas and what we're doing about it
4. **Competitive landscape:** Any market changes affecting campaigns?
5. **ICP validation:** Are the meetings with the right people? Adjust if not.
6. **Next month plan:** New segments to test, new signals to add, volume targets

### Monthly Reporting
- [ ] Pull full month stats from PlusVibe
- [ ] Calculate: cost per meeting, cost per reply, cost per lead
- [ ] Compare to benchmarks and previous months
- [ ] Identify top 3 wins and top 3 improvements
- [ ] Deliver to client before review call

### Infrastructure Maintenance
- [ ] Check domain health (any blacklisted?)
- [ ] Rotate out any domains with declining reputation
- [ ] Review sending limits — scale up if healthy, scale down if issues
- [ ] Check warmup status on any new domains added
- [ ] Review PlusVibe billing (charged per stored lead — delete leads from completed campaigns)

---

## Quarterly

### Strategic Review
- [ ] Full ICP review: is the targeting still right based on 3 months of data?
- [ ] Full copy audit: which angles generated the most meetings?
- [ ] ROI analysis: total spend vs pipeline generated vs deals closed
- [ ] Identify expansion opportunities:
  - New segments to target
  - New signals to build
  - New channels (LinkedIn, events, content)
- [ ] Update client contract if scope changing
- [ ] Plan next quarter's campaign calendar

---

## Useful Skills for Client Management

| Task | Skill to Call |
|------|--------------|
| Grade campaign copy | `/spam-guard` |
| Diagnose underperforming campaign | `/diagnose-campaign` |
| Build new lead list | `/blitz-pipeline` |
| Classify and handle replies | `/reply-classifier` |
| Analyze campaign performance | `/performance-analysis` |
| Write new email sequences | `/cold-email-sequence` |
| Check copy for spam triggers | `/spam-guard` |
| Benchmark against standards | `/campaign-benchmarking` |
| Prepare for client meeting | `/meeting-prep-dossier` |
| Create new client workspace | the client template in `clients/` |
