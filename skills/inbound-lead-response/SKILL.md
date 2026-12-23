---
name: inbound-lead-response
description: "Respond to inbound leads quickly and route them well: demo requests, trials, forms and chat. Use for: speed to lead, inbound routing, demo request flow, form follow-up, inbound SDR."
---
# Inbound Lead Response

Someone who asks for help is comparing you with others right now.

## The path
`request -> match -> enrich -> decide -> book or help -> confirm someone acted`

1. **Match first.** Customer, open deal, known company or new? Match on company, not only email.
2. **Ask less.** Look up what you can. Each extra form field loses people.
3. **Decide with simple rules.** Fit, what they asked for, and who owns the account.
4. **Offer a time on the spot** for a good fit.
5. **Help the rest honestly.** Send the right guide, plan or trial.
6. **Give the rep context:** what they asked, what they did, and one good opening question.

## Set a promise and a fallback
Write how fast a person should respond, in working hours. If nobody acts, move the lead to a named fallback and say so. Track the time to a **human** answer. An automatic email does not count.

## Common failures
| Failure | Check |
|---|---|
| Lead has no active owner | Run `/crm-outcome-audit` daily |
| Customer treated as a new lead | Match before you route |
| Personal email looks like a poor fit | Ask for the company, or look at product use |
| Form works but the alert does not | Send a test lead every day |
| Rep is away | Routing checks availability |

See `/lead-routing` for tested routing code and `/revops` for definitions.
