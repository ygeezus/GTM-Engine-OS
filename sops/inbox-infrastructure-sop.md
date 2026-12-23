# Inbox infrastructure

Set up email so cold outreach arrives and your main domain stays safe.

## Principles
1. **Never send cold email from your main domain.**
2. **Spread the risk.** Use several domains and more than one provider, so one problem does not stop everything.
3. **Low and steady wins.** Volume per inbox stays small.
4. **Reputation is slow to build and quick to lose.**

## 1. Plan
Work back from how many people you can **answer** well in a day, not how many you can send to. Then count the inboxes that low volume needs. Keep a spare set warming.

## 2. Buy domains
- Close to your brand, easy to read and say
- Common endings that people trust
- Forward each one to your real site
- Record the owner, purchase date and purpose

Example: main domain `northwind.example`, sending domains `getnorthwind.example` and `northwind-team.example`.

## 3. Create inboxes
- Real names with a photo and signature
- Only a few inboxes per domain
- A mix of mail providers
- Two-step login on every account

## 4. Set the records
| Record | What it does |
|---|---|
| MX | Lets you receive replies |
| SPF | Lists who may send for you. Keep exactly one |
| DKIM | Signs your mail |
| DMARC | Says what to do when a check fails, and where to send reports |

Check them with [domain-health-check](../skills/domain-health-check/SKILL.md). Use a custom tracking domain only if you track. Not tracking is safer.

## 5. Warm up
Build up slowly over several weeks with real-looking, two-way mail. Keep warming while you send. Do not start a campaign early because the calendar says so.

## 6. Start sending
Send in the recipient's working hours, spread through the day. Increase in small steps. If anything looks worse, go back a step.

## 7. Watch
| How often | Check |
|---|---|
| Daily | Bounces, complaints, disconnected inboxes |
| Weekly | Results by provider and domain, blocklists |
| Monthly | Which domains to rest, replace or retire |

## Common mistakes
- Sending from new inboxes before they are ready
- Putting every inbox on one provider
- Buying more inboxes to hide a weak message
- Ignoring replies that land in a sending inbox
- Replacing a domain without finding out why it failed

When mail stops arriving, use [deliverability issues](deliverability-issues.md).
