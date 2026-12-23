<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="assets/hero.png">
  <img src="assets/hero.gif" alt="GTM Engineering OS. Many scattered dots become one clear line. Built by Yohannes Ghebreyesus." width="100%">
</picture>

# GTM Engineering OS

An operating system for go-to-market engineering: the **motions** that create pipeline, the **skills** to run them, the **agents** that do the work, and the **systems** that keep it honest.

Use it to learn the discipline, set up GTM at a company, or give an AI agent the context to help you.

Built by **[Yohannes Ghebreyesus](https://www.linkedin.com/in/yohannes-ghebreyesus/)**, GTM engineer in San Francisco.

**[Motions](motions/README.md)** · **[Skills](skills/README.md)** · **[Agents](agents/README.md)** · **[Systems](systems/README.md)** · **[Architecture](docs/architecture.md)** · **[Try it](#try-it)** · **[Review it](#how-to-review-this-repo)**

## What GTM engineering is

GTM engineering turns a go-to-market strategy into systems that run. It sits between sales, marketing, RevOps and engineering. The job is to find the right buyers, reach them for a real reason, get them to the right person, and learn from what happens.

![The GTM loop in ten stages, from win/loss to learning and back](assets/loop.svg)

## How it fits together

```
        MOTIONS                    a reason to talk, turned into pipeline
  competitor followers, engagement, hiring, conferences, past champions ...
                                     |
                                     v
        AGENTS                     who does each job
  list builder -> signal scout -> message writer -> AI reply agent -> meetings
                                     |
                                     v
        SKILLS                     how to do each step well
  research, scoring, enrichment, copy, creative, routing, CRM, testing
                                     |
                                     v
        SYSTEMS + CONTEXT          what runs, what is true, what words mean
  signal engine, reply agent, CRM sync, checks, ontology, company brief
```

Three rules hold it together:
1. **Fit decides who. Signals decide when.**
2. **Code does the math, models judge with evidence, people approve.**
3. **Check the outcome, not the response.** A tool can report success while a lead sits with nobody.

## GTM motions

A motion is a repeatable way to turn a signal into pipeline. Each page covers who to reach, where the signal comes from, how to build it, what to say and what goes wrong.

1. [**Competitor followers**](motions/01-competitor-followers.md): people who follow a competitor's company page and match your buyer.
2. [**LinkedIn likes and comments**](motions/02-post-engagement.md): people who comment on, repost or like posts about the problem you solve.
3. [**Hiring signal**](motions/03-hiring-signal.md): leaders at companies hiring for a role tied to your problem.
4. [**Website visitors**](motions/04-website-visitors.md): companies, and sometimes people, who view high-intent pages.
5. [**Lookalikes of best customers**](motions/05-customer-lookalikes.md): companies that share the traits of customers who bought, stayed and grew.
6. [**New leader**](motions/06-new-leader.md): people who recently took over the team you sell to.
7. [**Past champions**](motions/07-past-champions.md): former users, buyers and supporters who are now at a new company.
8. [**Closed-lost revival**](motions/08-closed-lost-revival.md): companies that evaluated you and did not buy.
9. [**Product usage**](motions/09-product-usage.md): self-serve accounts where usage is growing, spreading or close to a limit.
10. [**Funding and expansion**](motions/10-funding-expansion.md): companies that raised money, opened a location, entered a market or made an acquisition.
11. [**Competitor reviews**](motions/11-competitor-reviews.md): companies that are unhappy with a tool you can replace.
12. [**Tech stack**](motions/12-tech-stack.md): companies that run a tool you replace, extend or connect to.
13. [**Conference targeting**](motions/13-conference-targeting.md): attendees, speakers, sponsors and exhibitors at events your buyers care about.
14. [**Lead magnet**](motions/14-lead-magnet.md): people who ask for, open and use something you made.
15. [**Warm introductions**](motions/15-warm-introductions.md): target accounts where a customer, investor, advisor or teammate knows the buyer.
16. [**Competitor ad engagement**](motions/16-competitor-ad-engagement.md): people who react to or comment on a competitor's public ads, and the companies those ads aim at.
17. [**Niche directories**](motions/17-niche-directories.md): local, licensed and specialist businesses with a small online footprint.

Not sure which to run? [Choose by company type](motions/README.md#choose-by-company).

## Systems

Working code for the parts that should keep running when nobody is watching. Each one has tests and a guide to connecting your own tools. [See the full map and build order](systems/README.md).

- [**Signal engine**](systems/signal-engine/README.md): who to talk to now, and why
- [**Enrichment waterfall**](systems/enrichment-waterfall/README.md): find contact details without overspending
- [**Campaign guard**](systems/campaign-guard/README.md): stop a bad launch, pause a harmful campaign
- [**AI reply agent**](systems/reply-agent/README.md): sort replies, draft answers, send only what a person approved
- [**Meeting handoff**](systems/meeting-handoff/README.md): tell the right rep once, with context
- [**CRM sync**](systems/crm-sync/README.md): keep records current without overwriting people
- [**Learning loop**](systems/learning-loop/README.md): decide what to keep, change or stop
- [**n8n watchdog**](systems/n8n-watchdog/README.md): notice when automations stop

## Agents

One job each, with a clear handoff and a list of things it must never do. [See how to set up the team](agents/README.md).

**Direction.** Set the goal, learn from results and check the work.

- [**Chief of staff**](agents/direction/chief-of-staff.md): Turn goals into tasks, send each one to the right agent, and show a person what needs a decision.
- [**Win/loss analyst**](agents/direction/win-loss-analyst.md): Explain why customers buy, and turn it into rules other agents can use.
- [**Reviewer**](agents/direction/reviewer.md): Find the reason this should not ship.

**Pipeline.** Find the right accounts and start conversations.

- [**List builder**](agents/pipeline/list-builder.md): Produce a clean list of the right companies and people.
- [**Research agent**](agents/pipeline/research-agent.md): Answer one question well, with evidence.
- [**Signal scout**](agents/pipeline/signal-scout.md): Answer "who should we talk to this week, and why?"
- [**Message writer**](agents/pipeline/message-writer.md): Write a message the buyer would want to receive.
- [**Campaign operator**](agents/pipeline/campaign-operator.md): Launch the approved campaign exactly as approved.
- [**Event agent**](agents/pipeline/event-agent.md): Fill the calendar before the event, and keep every promise after it.

**Conversations.** Answer people, book time and keep promises.

- [**AI reply agent**](agents/conversations/ai-reply-agent.md): Make sure nobody who raises a hand is left waiting.
- [**Inbound agent**](agents/conversations/inbound-agent.md): Get good inbound leads to the right person fast, and help everyone else kindly.
- [**Meeting agent**](agents/conversations/meeting-agent.md): Turn "yes" into a meeting that happens and is worth it.
- [**Follow-up agent**](agents/conversations/follow-up-agent.md): Keep every promise, and bring back conversations worth having.

**Creative.** Make things that help a buyer picture the result.

- [**Creative studio**](agents/creative/creative-studio.md): Show instead of tell.
- [**Content agent**](agents/creative/content-agent.md): Make the ideas in sales calls useful to people who have not met us.

**Revenue operations.** Keep records, deals, customers and systems healthy.

- [**CRM steward**](agents/revenue-operations/crm-steward.md): Make the CRM something people can trust.
- [**Deal coach**](agents/revenue-operations/deal-coach.md): Help reps see risk early.
- [**Expansion agent**](agents/revenue-operations/expansion-agent.md): Notice when a customer is ready for more, or is slipping away.
- [**Deliverability agent**](agents/revenue-operations/deliverability-agent.md): Keep email arriving.
- [**Reliability watch**](agents/revenue-operations/reliability-watch.md): Notice a broken system before a rep does.

Ready to run without you? See [automations](agents/automations.md).

## Skills

A skill is a guide for one job: when to use it, the steps, the rules and the expected output. People can read them. AI agents can follow them. Click a group to open its list.

<!-- skills:start -->
<details>
<summary><b>Win/loss and customer evidence</b> (12)</summary>

- [win-loss-analysis](skills/win-loss-analysis/SKILL.md): Find why deals are won and lost from CRM, calls and billing, then turn it into ICP rules and changes to the GTM system.
- [win-loss-rewind](skills/win-loss-rewind/SKILL.md): Won/Lost/10X — builds a customer-fit discriminator by working backward from outcome (which customers won, which were lost, and which are 10X, meaning...
- [dossier-data-auditor](skills/dossier-data-auditor/SKILL.md): Pre-flight partner to the dossier-builder skill — audit customer/prospect data quality before a dossier build (or after, or standalone).
- [dossier-builder](skills/dossier-builder/SKILL.md): Build per-account customer or prospect dossiers from every system a company has — Gong/calls, CRM, billing, product, support, email — joined into a...
- [transcript-analysis](skills/transcript-analysis/SKILL.md): Extract actionable intelligence from sales call transcripts.
- [objection-mining](skills/objection-mining/SKILL.md): Systematically extract, classify, and pre-handle prospect objections from sales data.
- [customer-research](skills/customer-research/SKILL.md): Conduct, analyze, or synthesize customer research.
- [illumination-questions](skills/illumination-questions/SKILL.md): Principle-driven cold email copywriting based on Josh Braun's Poke the Bear methodology.
- [situation-mining](skills/situation-mining/SKILL.md): Mine prospect situations for diagnostic messaging using Stealth Offer framework.
- [reddit-insights](skills/reddit-insights/SKILL.md): Search and analyze Reddit content using semantic AI search via reddit-insights.com MCP server.
- [market-research](skills/market-research/SKILL.md): Run validated search processes against a company or person.
- [gtm-market-deep-research](skills/gtm-market-deep-research/SKILL.md): Run a deep market-intelligence research pass on how a specific industry/segment adopts a category of tooling, and convert the findings into...

</details>

<details>
<summary><b>ICP, personas and ontology</b> (11)</summary>

- [gtm-ontology](skills/gtm-ontology/SKILL.md): Define what GTM words and records mean, how they connect, and which system wins when two disagree.
- [icp-architect](skills/icp-architect/SKILL.md): Use when building or refining an Ideal Customer Profile (ICP), defining target personas, mapping buyer psychographics, or discovering where prospects...
- [icp-matrix-builder](skills/icp-matrix-builder/SKILL.md): Build comprehensive Ideal Customer Profile matrices that define exactly who to target.
- [icp-onboarding](skills/icp-onboarding/SKILL.md): Conversational intake for cold email campaigns.
- [icp-prompt-builder](skills/icp-prompt-builder/SKILL.md): Interactive loop that builds and tunes an AI prompt for evaluating whether a company fits a client's ICP.
- [persona-development](skills/persona-development/SKILL.md): Build detailed buyer personas grounded in real data, not assumptions.
- [segment](skills/segment/SKILL.md): Define one target segment before building a list: criteria, volume, signals, pain, offer and disqualifiers.
- [positioning-basics](skills/positioning-basics/SKILL.md): Help founders and marketers nail their positioning.
- [product-marketing](skills/product-marketing/SKILL.md): Create or update their product marketing context document.
- [gtm-strategy](skills/gtm-strategy/SKILL.md): Generate GTM strategy docs with market research, TAM segmentation, personas, and campaign copy.
- [message-market-fit](skills/message-market-fit/SKILL.md): Systematic message-market fit testing engine.

</details>

<details>
<summary><b>Market and lists</b> (15)</summary>

- [list-builder](skills/list-builder/SKILL.md): META skill — build the largest possible qualified lead list for any request, end to end.
- [tam-directory-map](skills/tam-directory-map/SKILL.md): Map a whole market from public and trade directories instead of one database: government awards, licence rosters, associations and people search...
- [tam-mapping](skills/tam-mapping/SKILL.md): Build total addressable market databases for any B2B vertical.
- [tam-map](skills/tam-map/SKILL.md): Build a segmented, SMTP-verified, campaign-ready TAM from an ICP description.
- [ranked-list-builder](skills/ranked-list-builder/SKILL.md): Build a verified lead list that arrives sorted best-fit-first, with a reason beside every account.
- [lookalike-list-builder](skills/lookalike-list-builder/SKILL.md): Expand from known-good customers to a ranked list of similar companies.
- [list-expander](skills/list-expander/SKILL.md): Expand a hard-to-build niche list from ~10 known-good seed companies into a full qualified TAM.
- [playbook-lookalikes](skills/playbook-lookalikes/SKILL.md): Turns one customer case study into the tightest list of companies that would read that case study and see themselves.
- [gtm-prospecting](skills/gtm-prospecting/SKILL.md): Choose the right way to prospect: deep research on one account, a list for a segment, or contacts for accounts you already have.
- [prospecting](skills/prospecting/SKILL.md): Find, qualify, and build a list of prospects to reach out to, across B2B SaaS, general B2B, or local small businesses.
- [google-search-operators](skills/google-search-operators/SKILL.md): Google search operator library and Serper runner for account research and signal detection.
- [google-maps-list-builder](skills/google-maps-list-builder/SKILL.md): Scrape Google Maps for local businesses by category and location, output CSV ready for cold email enrichment.
- [local-directory-scraper](skills/local-directory-scraper/SKILL.md): Builds lead lists from public directories, association websites, local business listings, and Google Maps.
- [linkedin-sourcing](skills/linkedin-sourcing/SKILL.md): Find companies, creators and high-intent posts on LinkedIn for an ICP, then turn relevant engagers into a reviewed list.
- [competitor-engagers](skills/competitor-engagers/SKILL.md): Find people actively engaging with competitor LinkedIn posts.

</details>

<details>
<summary><b>Qualify, enrich and verify</b> (21)</summary>

- [account-qualification](skills/account-qualification/SKILL.md): Systematically evaluate whether a target account is worth pursuing.
- [qualification-scorer](skills/qualification-scorer/SKILL.md): Use when scoring leads, qualifying prospects, prioritizing pipeline, deciding which accounts to pursue, or building a lead scoring model.
- [company-icp-classifier](skills/company-icp-classifier/SKILL.md): Decide whether each company really fits a target, using company data and website evidence, with quotes and an explicit unclear verdict.
- [icp-score-leads](skills/icp-score-leads/SKILL.md): Score a batch of accounts against a written ICP rubric with an LLM, one record per call, with reasons and a resumable run.
- [calibrated-judge](skills/calibrated-judge/SKILL.md): Score rows with Jev, TypeSafe's calibrated evaluation model, and get a probability plus one of four actions (accept, reject, review, insufficient)...
- [crawford](skills/crawford/SKILL.md): Build evidence packets for a list of companies or people (Crawford "Job 8").
- [jev-company-classifier](skills/jev-company-classifier/SKILL.md): Classify companies against a target type with a calibrated decision model that returns probabilities, so code can set thresholds and send unsure rows...
- [jev-industry-classifier](skills/jev-industry-classifier/SKILL.md): Assign an industry to a raw list of domains from website evidence and a fixed taxonomy, with parked and dead sites separated.
- [enrichment-pipeline](skills/enrichment-pipeline/SKILL.md): Enrich a CSV of companies or contacts through a provider waterfall while keeping raw data, cost and provenance.
- [gtm-enrichment](skills/gtm-enrichment/SKILL.md): Plan and run contact enrichment: check inputs, choose providers, order them, verify results and hand off a clean list.
- [blitz-pipeline](skills/blitz-pipeline/SKILL.md): Build a contact list end to end from a B2B data API: companies, decision makers, emails and verification.
- [techsight-enrichment](skills/techsight-enrichment/SKILL.md): Add a technology column to an account list by scanning each website, resumably, then join the result to every stage of a pipeline.
- [email-verify](skills/email-verify/SKILL.md): Verify an email list before sending and keep deliverable addresses only.
- [mailtester-ninja-verify](skills/mailtester-ninja-verify/SKILL.md): Bulk email verification via the MailTester Ninja API.
- [jev-email-match](skills/jev-email-match/SKILL.md): Check that an enriched email belongs to this person at this company, before upload.
- [linkedin-email-recovery](skills/linkedin-email-recovery/SKILL.md): Recover missing or undeliverable work emails by resolving the right LinkedIn profile first, then looking up and verifying.
- [company-name-cleaner](skills/company-name-cleaner/SKILL.md): Clean company names so they read naturally in a sentence, and never invent a word.
- [job-title-cleaner](skills/job-title-cleaner/SKILL.md): Cleans job titles in CSVs or lead lists with Azure OpenAI, one row per request, into short normalized outbound-friendly forms.
- [playbook-first-name-cleaning](skills/playbook-first-name-cleaning/SKILL.md): Turns the raw first-name field on a lead row into the name a person would actually be greeted by, so it can open an email.
- [playbook-social-link-finding](skills/playbook-social-link-finding/SKILL.md): Resolve a company domain to its verified official social profile URLs (LinkedIn, X, Facebook, Instagram, YouTube, TikTok).
- [list-quality-scorecard](skills/list-quality-scorecard/SKILL.md): Pre-send quality scorecard for any lead list.

</details>

<details>
<summary><b>Signals and priority</b> (20)</summary>

- [buying-window](skills/buying-window/SKILL.md): Score whether an account has a reason to buy now, using dated signals that decay.
- [trigger-library](skills/trigger-library/SKILL.md): Pick buying triggers by the change they reveal, where to detect them, how long they last and which problem they imply.
- [trigger-mapping](skills/trigger-mapping/SKILL.md): Map business events to outreach triggers.
- [intent-signals](skills/intent-signals/SKILL.md): Detect, categorize, and score buying intent signals from multiple data sources.
- [signal-scanner](skills/signal-scanner/SKILL.md): Use when searching for buying signals, detecting intent data, scoring prospect readiness, or monitoring accounts for trigger events.
- [signal-validator](skills/signal-validator/SKILL.md): Recommend which signals to run for a campaign, validate signals from positive responder data, and build the Clay/Apify setup for confirmed signals.
- [lead-prioritization](skills/lead-prioritization/SKILL.md): Rank leads by conversion probability using weighted scoring models.
- [playbook-fundraising](skills/playbook-fundraising/SKILL.md): Produces a copy-ready sentence about a company's funding round, and the list-building filters that select companies which have ever raised or raised...
- [playbook-hiring-surge](skills/playbook-hiring-surge/SKILL.md): Produces a copy-ready clause about a company adding people to one specific department in the last 6 months, plus the department-level headcount...
- [playbook-job-posting-language](skills/playbook-job-posting-language/SKILL.md): Produces a copy-ready clause about a role a company is currently hiring for, filtered by language the client cares about (for example "cold call"...
- [playbook-new-in-role](skills/playbook-new-in-role/SKILL.md): Produces a copy-ready clause about someone who recently started or changed into their current job title.
- [playbook-linkedin-engagement](skills/playbook-linkedin-engagement/SKILL.md): Turn the people who like and comment on a source account's LinkedIn posts (a competitor, or one of the client's own customers) into ICP-filtered...
- [playbook-social-posts](skills/playbook-social-posts/SKILL.md): Fetches the most recent usable LinkedIn post from a company page OR a person's profile and stores the post content itself, with an optional AI...
- [playbook-warm-intros](skills/playbook-warm-intros/SKILL.md): Build prospect lists where the prospect is already one hop from the client, and write the line that says so.
- [playbook-ad-library](skills/playbook-ad-library/SKILL.md): Produces a line about what a company is currently advertising on Facebook and Instagram, from the Meta Ad Library.
- [playbook-pricing-page](skills/playbook-pricing-page/SKILL.md): Decides whether a company publishes public self-serve pricing and extracts its plan tiers, price points and feature axis.
- [playbook-case-study-page](skills/playbook-case-study-page/SKILL.md): Finds a prospect company's own case-study or customer-stories page and pulls one named customer off it, so email 1 can open with "saw your work with...
- [playbook-tech-on-website](skills/playbook-tech-on-website/SKILL.md): Decides which named technologies a company actually runs on its website, verified against the live site.
- [playbook-google-site-search](skills/playbook-google-site-search/SKILL.md): Checks whether a company's own website mentions a specific keyword, using one simple Google site: query per keyword through a SERP API, and turns the...
- [playbook-name-to-other-prospects](skills/playbook-name-to-other-prospects/SKILL.md): Names 2 other right-fit people at the prospect's own company so an email can ask "is this you or them?" without ever naming the person being emailed.

</details>

<details>
<summary><b>Offers and lead magnets</b> (9)</summary>

- [lead-magnet-builder](skills/lead-magnet-builder/SKILL.md): Create a lead magnet that solves one real problem and shows who is worth a sales call: idea, build, delivery, follow-up and measurement.
- [lead-magnet-brainstorm](skills/lead-magnet-brainstorm/SKILL.md): Helps the user come up with free lead magnets or hooks to offer in cold emails.
- [lead-magnets](skills/lead-magnets/SKILL.md): Create, plan, or optimize a lead magnet for email capture or lead generation.
- [offer-builder](skills/offer-builder/SKILL.md): ALWAYS invoke this skill — never answer manually — any time a user pastes or describes a complex/sophisticated market, industry, sector, or vertical...
- [offers](skills/offers/SKILL.md): Design, construct, or improve an offer — the thing they actually sell — including value framing, bonus stacking, guarantee design, scarcity/urgency...
- [free-tools](skills/free-tools/SKILL.md): Plan, evaluate, or build a free tool for marketing purposes — lead generation, SEO value, or brand awareness.
- [pricing](skills/pricing/SKILL.md): Pricing decisions, packaging, or monetization strategy.
- [case-study-builder](skills/case-study-builder/SKILL.md): Turn client wins into formatted case studies for proposals, social proof, and sales conversations.
- [testimonial-collector](skills/testimonial-collector/SKILL.md): Systematically gather, score, and format client testimonials.

</details>

<details>
<summary><b>AI creative</b> (11)</summary>

- [personalized-sample-studio](skills/personalized-sample-studio/SKILL.md): Make a small, useful creative sample for an interested prospect using their real product, then draft the message that shares it.
- [ad-creative-research](skills/ad-creative-research/SKILL.md): Turn public competitor ads into tested creative briefs: capture, clean, find durable patterns, decode them and write original briefs with an approval...
- [ad-creative](skills/ad-creative/SKILL.md): Generate, iterate, or scale ad creative — headlines, descriptions, primary text, or full ad variations — for any paid advertising platform.
- [product-image-realism](skills/product-image-realism/SKILL.md): Prompt and check AI product and lifestyle images so they look like real photos and keep the product accurate.
- [ai-ugc-video-ads](skills/ai-ugc-video-ads/SKILL.md): Plan and produce short AI video ads that feel native to social: script, shot list, generation, edit and disclosure.
- [photo-walkthrough-video](skills/photo-walkthrough-video/SKILL.md): Turn a set of property or venue photos into one smooth walkthrough video without inventing rooms or objects.
- [image](skills/image/SKILL.md): Create, generate, edit, or optimize images for marketing — blog heroes, social graphics, product mockups, profile banners, listing visuals, or brand...
- [video](skills/video/SKILL.md): Create, generate, or produce video content using AI tools or programmatic frameworks.
- [deck-generator](skills/deck-generator/SKILL.md): Generate professional presentations with AI-generated images.
- [creative-angles](skills/creative-angles/SKILL.md): Generate ranked creative angles from hidden signals using lateral thinking.
- [playbook-creative-ideas](skills/playbook-creative-ideas/SKILL.md): The 3-bullet creative ideas email.

</details>

<details>
<summary><b>Copy and messaging</b> (16)</summary>

- [cold-email-sequence](skills/cold-email-sequence/SKILL.md): Write a short cold email sequence modeled on proven examples, one problem per email.
- [sequence-architecture](skills/sequence-architecture/SKILL.md): Design multi-step outbound sequences that convert.
- [copy-frameworks](skills/copy-frameworks/SKILL.md): Battle-tested cold email copy frameworks that earn replies.
- [winning-copy-extraction](skills/winning-copy-extraction/SKILL.md): Extract, analyze, and replicate the patterns behind your highest-performing email copy.
- [personalization-engine](skills/personalization-engine/SKILL.md): Turn raw prospect data into compelling personalized email elements.
- [personalization-subagent-pattern](skills/personalization-subagent-pattern/SKILL.md): Reusable approval-loop pattern for fanning out lead personalization across parallel Claude Code Task sub-agents.
- [playbook-ai-specificity](skills/playbook-ai-specificity/SKILL.md): Writes the one sentence that makes a generic offer feel written for this one company.
- [cold-email-angle-tester](skills/cold-email-angle-tester/SKILL.md): Initial prompt for testing cold email angles per marketing persona.
- [campaign-copywriting](skills/campaign-copywriting/SKILL.md): Creates cold email copy through a stepwise confirmation process.
- [executive-vs-user-messaging](skills/executive-vs-user-messaging/SKILL.md): Write different messages for the person who signs and the person who uses the product, and connect the two.
- [copywriting](skills/copywriting/SKILL.md): Write, rewrite, or improve marketing copy for any page, including homepage, landing pages, pricing pages, feature pages, about pages, or product...
- [copy-editing](skills/copy-editing/SKILL.md): Edit, review, or improve existing marketing copy, or refresh outdated content.
- [plain-writing](skills/plain-writing/SKILL.md): Remove AI writing patterns from prose.
- [voice-extractor](skills/voice-extractor/SKILL.md): Extract and document someone's authentic writing voice from samples.
- [marketing-psychology](skills/marketing-psychology/SKILL.md): Apply psychological principles, mental models, or behavioral science to marketing.
- [spam-guard](skills/spam-guard/SKILL.md): Always-on spam word filter and deliverability guardrails for all cold email copy.

</details>

<details>
<summary><b>Campaigns and channels</b> (21)</summary>

- [gtm-campaign](skills/gtm-campaign/SKILL.md): Take a verified list and approved message from setup to launch and the first days of monitoring.
- [gtm-campaign-ideas](skills/gtm-campaign-ideas/SKILL.md): GTM campaign ideation skill — recommend signal types, data sources, automation workflows, and campaign angles based on a client's ICP, vertical...
- [campaign-strategy](skills/campaign-strategy/SKILL.md): Generates 15-25+ cold outbound campaign ideas with targeting strategies, AI personalization approaches, and value propositions.
- [campaign-launch](skills/campaign-launch/SKILL.md): Full cold email campaign setup from CSV to sending.
- [campaign-platform-defaults](skills/campaign-platform-defaults/SKILL.md): Set safe defaults for email and LinkedIn sending tools before launch: inboxes, limits, variables, tracking, stop rules and draft-first checks.
- [signal-campaign-builder](skills/signal-campaign-builder/SKILL.md): Build an outbound campaign from a buying signal such as hiring, funding, technology, product usage or an event.
- [outbound-engine](skills/outbound-engine/SKILL.md): Design, analyze, and optimize cold outbound email campaigns for Instantly.
- [cold-email-kickoff](skills/cold-email-kickoff/SKILL.md): Single "start here" orchestrator for new cold email operators.
- [cold-email-starter-kit](skills/cold-email-starter-kit/SKILL.md): Complete beginner-friendly cold email toolkit.
- [cold-email-weekly-rhythm](skills/cold-email-weekly-rhythm/SKILL.md): Operational playbook for running cold email continuously.
- [linkedin-outreach](skills/linkedin-outreach/SKILL.md): Plan a careful LinkedIn campaign: profile, audience, connection note, messages, pacing and reply handling.
- [cold-call-scripts](skills/cold-call-scripts/SKILL.md): Prepare a short cold call: opener, reason, question, objections, voicemail and no-show recovery.
- [emails](skills/emails/SKILL.md): Create or optimize an email sequence, drip campaign, automated email flow, or lifecycle email program.
- [ads](skills/ads/SKILL.md): Paid advertising campaigns on Google Ads, Meta (Facebook/Instagram), LinkedIn, Twitter/X, or other ad platforms.
- [events](skills/events/SKILL.md): Plan, run, sponsor, speak at, or get pipeline from events — webinars, conferences, trade shows, meetups, dinners, workshops, virtual summits, or user...
- [influencer-marketing](skills/influencer-marketing/SKILL.md): Run influencer, creator, or ambassador partnerships to promote their product — finding and vetting partners, structuring deals, briefing creators...
- [launch](skills/launch/SKILL.md): Plan a product launch, feature announcement, or release strategy.
- [referrals](skills/referrals/SKILL.md): Create, optimize, or analyze a referral program, affiliate program, or word-of-mouth strategy.
- [domain-health-check](skills/domain-health-check/SKILL.md): Check MX, SPF, DKIM and DMARC for sending domains and explain what to fix.
- [email-deliverability-audit](skills/email-deliverability-audit/SKILL.md): Diagnostic audit for a running cold email program.
- [deliverability-incident-response](skills/deliverability-incident-response/SKILL.md): Triage playbook for when cold email deliverability breaks.

</details>

<details>
<summary><b>RevOps, routing and CRM</b> (9)</summary>

- [hubspot-operations](skills/hubspot-operations/SKILL.md): Change or integrate HubSpot safely: properties, workflows, custom objects, permissions, the API and data quality.
- [crm-outcome-audit](skills/crm-outcome-audit/SKILL.md): Find silent CRM failures that API logs miss: records with archived owners, status and stage conflicts, unowned open leads, duplicates and stalled...
- [crm-hygiene-scanner](skills/crm-hygiene-scanner/SKILL.md): Use when auditing CRM data quality, finding duplicate records, identifying stale leads, cleaning pipeline data, or improving data hygiene.
- [lead-routing](skills/lead-routing/SKILL.md): Design, test and audit lead and account routing across a CRM and a scheduler.
- [revops](skills/revops/SKILL.md): Revenue operations, lead lifecycle management, or marketing-to-sales handoff processes.
- [product-signals-to-crm](skills/product-signals-to-crm/SKILL.md): Design the flow of product usage and billing data into the CRM so sales can act on it.
- [transcript-crm-enrich](skills/transcript-crm-enrich/SKILL.md): Turn a sales call transcript into structured CRM updates and a follow-up draft, with a quote behind every field.
- [attribution](skills/attribution/SKILL.md): Figure out which marketing actually drives conversions and revenue, choose or interpret an attribution model, or reconcile conflicting numbers across...
- [analytics](skills/analytics/SKILL.md): Set up, improve, or audit analytics tracking and measurement.

</details>

<details>
<summary><b>Replies and meetings</b> (4)</summary>

- [ai-reply-agent](skills/ai-reply-agent/SKILL.md): Set up an AI agent that reads replies, sorts them, drafts answers and waits for approval before anything is sent.
- [reply-classifier](skills/reply-classifier/SKILL.md): Classify and respond to cold email replies using PlusVibe MCP.
- [inbound-lead-response](skills/inbound-lead-response/SKILL.md): Respond to inbound leads quickly and route them well: demo requests, trials, forms and chat.
- [meeting-booking](skills/meeting-booking/SKILL.md): Book, confirm and rescue sales meetings: time zones, invites, reminders, no-shows and handoff to the rep.

</details>

<details>
<summary><b>Sales</b> (10)</summary>

- [meeting-prep-dossier](skills/meeting-prep-dossier/SKILL.md): Create a one-page brief before a sales call: account, people, recent events, CRM history, questions and risks.
- [account-research-brief](skills/account-research-brief/SKILL.md): Use when preparing to engage a target account, researching a company before outreach, or building pre-call intelligence.
- [lead-dossier](skills/lead-dossier/SKILL.md): Multi-source account research, cascade enrichment, and lead pipeline.
- [competitor-research](skills/competitor-research/SKILL.md): Runs Exa-powered research on a competitor product and saves a structured {competitor_slug}_research.json profile (what they do, target customer, key...
- [competitor-profiling](skills/competitor-profiling/SKILL.md): Research, profile, or analyze competitors from their URLs.
- [competitive-battlecard](skills/competitive-battlecard/SKILL.md): Use when analyzing competitors, creating sales battlecards, building competitive positioning, preparing for competitive deals, or updating...
- [sales-enablement](skills/sales-enablement/SKILL.md): Create sales collateral, pitch decks, one-pagers, objection handling docs, or demo scripts.
- [sales-playbook](skills/sales-playbook/SKILL.md): Price on value and prepare sales conversations: packaging, call structure, pricing options and upsell.
- [sales-pipeline](skills/sales-pipeline/SKILL.md): Turn website visitors, buying triggers and stalled deals into a worked pipeline, with suppression and routing.
- [revenue-intelligence](skills/revenue-intelligence/SKILL.md): Link sales calls, content and pipeline to revenue: call insights, attribution and client reports.

</details>

<details>
<summary><b>Measure and learn</b> (12)</summary>

- [experiment-design](skills/experiment-design/SKILL.md): Framework for running single-variable cold email experiments.
- [ab-testing](skills/ab-testing/SKILL.md): Plan, design, or implement an A/B test or experiment, or build a growth experimentation program.
- [performance-analysis](skills/performance-analysis/SKILL.md): Work out what a campaign's results mean and where to fix it, from delivery to revenue.
- [campaign-benchmarking](skills/campaign-benchmarking/SKILL.md): Judge results against a fair comparison: your own history, similar audiences and a control group.
- [positive-reply-scoring](skills/positive-reply-scoring/SKILL.md): Pulls replies from a Smartlead campaign, classifies each as positive/neutral/negative/OOO/bounce/unsubscribe using Claude, and reports the positive...
- [pull-results](skills/pull-results/SKILL.md): Pulls campaign metrics (sent, open, reply, interested, bounce, unsubscribe rates) from PlusVibe for one or all active campaigns, flags campaigns that...
- [campaign-diagnostics](skills/campaign-diagnostics/SKILL.md): Diagnose why a cold email campaign is underperforming.
- [diagnose-campaign](skills/diagnose-campaign/SKILL.md): Diagnose a cold email campaign against 8 proven failure patterns, apply the 4-lever fix sequence, and output a prioritized action plan.
- [campaign-debrief](skills/campaign-debrief/SKILL.md): Structured post-campaign learning capture that compounds intelligence over time.
- [weekly-gtm-report](skills/weekly-gtm-report/SKILL.md): Use when generating weekly GTM performance reports, summarizing pipeline activity, reviewing outreach metrics, or creating executive updates.
- [add-learning](skills/add-learning/SKILL.md): Record a campaign, sales or system lesson so the next session can use it.
- [wiki-lint](skills/wiki-lint/SKILL.md): Lint a project's wiki/ directory (Karpathy-style LLM Wiki + Dietl lifecycle states): catch orphan pages, missing cross-references, stale claims...

</details>

<details>
<summary><b>Production, agents and tools</b> (13)</summary>

- [automation-reliability](skills/automation-reliability/SKILL.md): Move GTM scripts, bots and syncs to production and prove they still work: hosting, secrets, retries, idempotency, monitoring and incident response.
- [gtm-slack-agent](skills/gtm-slack-agent/SKILL.md): Design a Slack or MCP agent that answers CRM questions and proposes actions, with permissions, citations, approvals and evals.
- [agent-architecture-planner](skills/agent-architecture-planner/SKILL.md): Use when designing an autonomous agent, planning agent architecture, building a scheduled automation, or creating a Claude Code agent workflow.
- [clay-operations](skills/clay-operations/SKILL.md): Design Clay tables that stay cheap, traceable and maintainable: structure, waterfalls, AI columns, HTTP calls and CRM sync.
- [clay-playbooks](skills/clay-playbooks/SKILL.md): Index and shared harness for the 19 signal playbooks.
- [n8n-operations](skills/n8n-operations/SKILL.md): Build and run n8n workflows for GTM that survive real traffic: idempotency, error handling, versioning and liveness.
- [skill-eval](skills/skill-eval/SKILL.md): Run structured evals against any skill to measure output quality, find regressions, and iterate.
- [prompt-and-skill-refiner](skills/prompt-and-skill-refiner/SKILL.md): Improve, clean up, and make directive any prompt, system prompt, or SKILL.md by applying Anthropic's official prompt-engineering best practices...
- [anneal-prompt](skills/anneal-prompt/SKILL.md): Optimize an underperforming prompt using the anneal loop.
- [autoresearch](skills/autoresearch/SKILL.md): Run Karpathy-style autoresearch optimization on any content.
- [youtube-intelligence](skills/youtube-intelligence/SKILL.md): Scrape YouTube channel transcripts and extract them into structured GTM intelligence documents (infrastructure, campaign playbooks as SOPs, scaling...
- [youtube-transcript](skills/youtube-transcript/SKILL.md): Download YouTube video transcripts when user provides a YouTube URL or asks to download/get/fetch a transcript from YouTube.
- [article-extractor](skills/article-extractor/SKILL.md): Extract clean article content from URLs (blog posts, articles, tutorials) and save as readable text.

</details>

<details>
<summary><b>Growth, product-led and content</b> (11)</summary>

- [signup](skills/signup/SKILL.md): Optimize signup, registration, account creation, or trial activation flows.
- [onboarding](skills/onboarding/SKILL.md): Optimize post-signup onboarding, user activation, first-run experience, or time-to-value.
- [cro](skills/cro/SKILL.md): Optimize, improve, or increase conversions on any marketing page or form — including homepage, landing pages, pricing pages, feature pages, lead...
- [churn-prevention](skills/churn-prevention/SKILL.md): Reduce churn, build cancellation flows, set up save offers, recover failed payments, or implement retention strategies.
- [homepage-audit](skills/homepage-audit/SKILL.md): Full conversion audit for any homepage or landing page.
- [seo-audit](skills/seo-audit/SKILL.md): Audit, review, or diagnose SEO issues on their site.
- [ai-seo](skills/ai-seo/SKILL.md): Optimize content for AI search engines, get cited by LLMs, or appear in AI-generated answers.
- [programmatic-seo](skills/programmatic-seo/SKILL.md): Create SEO-driven pages at scale using templates and data.
- [seo-content-writer](skills/seo-content-writer/SKILL.md): Researches a target keyword (Keywords Everywhere, Data for SEO), scrapes and analyzes the top 10 results for content gaps, and writes an article...
- [linkedin-authority-builder](skills/linkedin-authority-builder/SKILL.md): Build a LinkedIn content system for thought leadership.
- [linkedin-profile-optimizer](skills/linkedin-profile-optimizer/SKILL.md): Audit and rewrite your LinkedIn profile to attract the right people.

</details>
<!-- skills:end -->

## How to use this repo

| Your goal | Path |
|---|---|
| **Create pipeline** | Choose one [motion](motions/README.md) and run it by hand for a small group |
| **Learn GTM engineering** | [Architecture](docs/architecture.md), then [win/loss](skills/win-loss-analysis/SKILL.md), then one skill from each group |
| **Set it up at a company** | Fill in [`company/`](company/README.md), adapt the [ontology](ontology/gtm.yaml), run a [first batch](docs/first-batch.md) |
| **Build an agent team** | Follow the [setup order](agents/README.md#set-up-the-team-in-order) |
| **Work with several clients** | Copy the template in [`clients/`](clients/README.md) |
| **Fix one problem** | `python3 tools/find_skill.py route inbound leads` |

## How to review this repo

**In 5 minutes:** this page and one motion, such as [conference targeting](motions/13-conference-targeting.md).

**In 15 minutes,** one example of each kind of work:

| Look for | Open |
|---|---|
| Strategy and judgment | [Win/loss analysis](skills/win-loss-analysis/SKILL.md) |
| CRM and RevOps | [HubSpot operations](skills/hubspot-operations/SKILL.md) |
| Agent design | [AI reply agent](systems/reply-agent/README.md) and the [agent team](agents/README.md) |
| Production thinking | [Silent failures](knowledge/silent-failures.md) |
| Code | [Reply agent](systems/reply-agent/reply_agent.py) and its [tests](systems/reply-agent/test_reply_agent.py) |

**In 30 minutes,** run it.

### Try it
No account or API key needed. Requires Python 3.11 or newer.

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
make first-batch      # ten fictional accounts, with a reason for every decision
make systems          # reply agent, signals, enrichment, CRM and campaign checks
make check            # every test
make install-skills   # link the skills for your coding agent
```

[What is tested, and what is only a guide](docs/validation.md) · [How this maps to a GTM engineer's job](docs/role-map.md)

## What is in each folder

- [`motions/`](motions/README.md): ways to create pipeline
- [`systems/`](systems/README.md): working code that runs the operation
- [`agents/`](agents/README.md): the role of each AI agent, and how they work together
- [`skills/`](skills/README.md): how to do each job well
- [`sops/`](sops/README.md): procedures to follow step by step
- [`knowledge/`](knowledge/README.md): principles and lessons
- [`company/`](company/README.md): blank forms for your ICP, offer and personas
- [`clients/`](clients/README.md): a private workspace template for each client
- [`ontology/`](ontology/README.md): what each GTM word means
- [`foundation/`](foundation/README.md): a shared memory for people and agents
- [`examples/`](examples/README.md): demos to run on fictional companies
- [`docs/`](docs/README.md): architecture, testing and role map
- [`repos/`](repos/README.md): other GTM repos worth knowing
- [`tools/`](tools/README.md), [`tests/`](tests/README.md), [`lib/`](lib/README.md), [`assets/`](assets/README.md): support files
- [`START-HERE.md`](START-HERE.md): the in-depth win/loss method

## Safety
- Nothing is sent without a person approving the exact version.
- Keys stay in `.env`. Company and client data stay in ignored folders.
- All examples are fictional.

Some skills are adapted from open-source projects. The [catalog](skills/README.md) marks which ones, and each names its author.
