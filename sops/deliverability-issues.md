# Deliverability issues

Use this when email stops arriving or results drop suddenly.

## 1. Confirm it is delivery
- Send test messages to inboxes at different mail providers.
- Compare results by provider, domain and campaign.
- If messages arrive everywhere, stop here. The list, problem or offer needs work instead.

## 2. Limit the damage
- [ ] Pause the affected campaigns
- [ ] Leave healthy senders running
- [ ] Tell whoever owns the campaign
- [ ] Write down when it began and what changed

## 3. Find the cause
| Check | Question |
|---|---|
| List | Where did it come from, and when was it verified? |
| Records | Do MX, SPF, DKIM and DMARC still pass? |
| Senders | Is any inbox disconnected, new or sending more than usual? |
| Reputation | Is a domain on a blocklist? |
| Message | Any new link, image, tracking or misleading subject? |
| Complaints | Did people mark it as spam? Why would they? |

## 4. Fix and return
1. Fix the cause you found, not everything at once.
2. Test again at each provider.
3. Restart small with your best contacts.
4. Increase only while results stay healthy.
5. If a domain does not recover, replace it and rest the old one.

## 5. Learn
Record the cause and add a check that would have caught it sooner. More detail: [deliverability troubleshooting](../knowledge/deliverability-troubleshooting.md).
