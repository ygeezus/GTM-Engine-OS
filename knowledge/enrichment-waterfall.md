# Enrichment waterfall

Ask the cheapest reliable source first. Pay the next one only for what is missing.

## Compare providers on your own data
Take 200 records you already know. For each provider measure:

`cost per correct result = total spend / (results found x share that is correct)`

A cheap provider with wrong answers is expensive. Test by segment, because results differ by region, company size and title.

## Order
1. CRM and cache
2. Free or public sources
3. Main provider
4. Second provider, only for misses
5. Manual research, only for top accounts

## Controls
- Stop when the field is found **and** passes validation.
- Set the spend cap in code.
- Store the raw response, source, date and cost.
- Set an expiry. Job titles age faster than company domains.
- Verify emails after the waterfall, whatever the provider says.
