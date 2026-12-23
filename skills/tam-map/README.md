# /tam-map

**Build your TAM in a terminal.**

A Claude Code skill + MCP server configuration that turns an ICP description into a segmented, SMTP-verified, campaign-ready contact list. One command, end-to-end pipeline, no spreadsheets.

---

## What this gives you

1. **`SKILL.md`** — a Claude Code skill you drop into `~/.claude/skills/tam-map/`
2. **`.mcp.json`** — three MCP servers configured (Spider.cloud + wrappers for AI Ark and Discolike)
3. **Wrapper scripts** — stub clients for the data providers you'll compose
4. **Prompt library** — ICP definition, fit scoring, and segment routing templates
5. **Worked example** — a complete TAM build for a vertical you can copy

---

## The pipeline

```
1. AI Ark         discover companies matching firmographics
2. Spider.cloud   crawl websites → tech + intent signals
3. Discolike      expand via lookalike domain search
4. IcyPeas        keyword-based company + people search
5. BlitzAPI       owner discovery + firmographics
6. Prospeo        LinkedIn → email + mobile enrichment
7. MillionVerifier  SMTP verification + catch-all flagging
8. Claude Haiku   score fit + segment by tier
9. Export         tier-a.csv / tier-b.csv / catch-all.csv
```

---

## Setup

### 1. Install Claude Code
```bash
# If you don't have it yet:
npm install -g @anthropic/claude-code
```

### 2. Drop the skill
```bash
mkdir -p ~/.claude/skills/tam-map
cp SKILL.md ~/.claude/skills/tam-map/SKILL.md
```

### 3. Configure MCP servers
```bash
cp .env.example .env
# Fill in API keys for: AI Ark, Discolike, Spider.cloud, BlitzAPI, Prospeo, MillionVerifier, IcyPeas, Anthropic

cp .mcp.json ~/.claude/.mcp.json
```

### 4. Run your first TAM
```bash
claude /tam-map "roofing contractors in TX, 5-50 employees, storm-damage specialists"
```

Output lands in `./output/{slug}/`:
- `tier-a.csv` — high-fit, SMTP-verified contacts
- `tier-b.csv` — medium-fit, verified
- `catch-all.csv` — catch-all domains, isolate into separate campaigns
- `report.md` — audit of every step + counts

---

## What you need (API keys)

| Provider | Used for | Get a key |
|----------|----------|-----------|
| Anthropic | Claude Haiku (classification) | [console.anthropic.com](https://console.anthropic.com) |
| AI Ark | Company discovery | [ai-ark.com](https://ai-ark.com) |
| Discolike | Lookalike expansion | [discolike.com](https://discolike.com) |
| Spider.cloud | Web crawl | [spider.cloud](https://spider.cloud) |
| IcyPeas | Keyword company/people search | [icypeas.com](https://icypeas.com) |
| BlitzAPI | Enrichment engine | [blitz-api.ai](https://blitz-api.ai) |
| Prospeo | Email + mobile finder | [prospeo.io](https://prospeo.io) |
| MillionVerifier | SMTP verification | [millionverifier.com](https://millionverifier.com) |

---

## Anti-patterns (don't)

- **Don't use raw GPT to "validate" emails.** LLMs hallucinate contacts. Use SMTP.
- **Don't mock databases in integration tests.** Mock/prod divergence hides broken pipelines.
- **Don't skip catch-all isolation.** Agency-heavy TAMs can bounce ~30% at delivery — isolate into separate campaigns.
- **Don't buy lists.** Free-email recipients trash sender reputation. Build, don't buy.
- **Don't run single-source enrichment.** One provider leaves significant coverage gaps. Run a 3+ source waterfall.
- **Don't track opens.** Pixel tracking hurts deliverability and returns false signal. Reply-only.

---

## License

MIT. Fork, remix, ship. Credit appreciated, not required.

---

**Built by [Adam Abdur-Rahman](https://revgrowth.ai) — RevGrowth.**

This is the infrastructure we use internally to run outbound across our client base. Open-sourcing the orchestration because the tools cost money but the pattern shouldn't.
