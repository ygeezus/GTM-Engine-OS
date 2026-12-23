---
name: domain-health-check
description: "Check MX, SPF, DKIM and DMARC for sending domains and explain what to fix. Use for: domain health, SPF check, DMARC check, why are we landing in spam."
---
# Domain Health Check

```bash
D=example.com
dig +short MX $D
dig +short TXT $D | grep -i 'v=spf1'
dig +short TXT _dmarc.$D
dig +short TXT <selector>._domainkey.$D     # ask your mail host for the selector
```

| Check | Healthy | Common fault |
|---|---|---|
| MX | Points to your mail host | Missing after a DNS move |
| SPF | Exactly one record, 10 lookups or fewer | Two SPF records, which fails |
| DKIM | Public key at the selector | Wrong selector, or key split badly |
| DMARC | A policy and a reporting address | Missing, or `p=none` forever |

## Rules
- A missing DKIM answer may mean you guessed the selector. Say so.
- Passing DNS checks does not prove inbox placement. Test that separately.
- If bounces jump, pause first and find the cause second.
- Compare with the last run. The change matters more than the snapshot.
