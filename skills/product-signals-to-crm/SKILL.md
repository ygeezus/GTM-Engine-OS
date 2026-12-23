---
name: product-signals-to-crm
description: "Design the flow of product usage and billing data into the CRM so sales can act on it. Use for: PLG, product-qualified lead, PostHog to HubSpot, Metronome, Stripe usage, who should sales call from self-serve."
---
# Product Signals to CRM

Send sales **decisions**, not events. Raw events belong in the warehouse.

## 1. Settle identity first
`user_id -> email -> workspace_id -> company domain -> CRM company`
- Decide what happens to personal emails, contractors, agencies and one company with many workspaces.
- Store the product `workspace_id` on the CRM record. Do not join on company name.
- Report the unmatched rate every run.

## 2. Send a small, stable set
| Field | Use |
|---|---|
| `workspace_id`, `plan` | Identity and context |
| `usage_7d`, `usage_prior_7d` | Trend, not only size |
| `active_users_7d` | Is it spreading in the team? |
| `limit_used_pct` | Upgrade timing |
| `spend_mtd` | From billing, the only source for money |
| `product_data_as_of` | Lets a rep see stale data |

## 3. Define a product-qualified account
Good company fit **and** a behavior that came before past upgrades. Find that behavior in the data. Do not choose it in a meeting. Test it with a holdout: accounts that qualify but that sales does not contact for a set time.

## 4. Build the sync
Warehouse or product API, one aggregate row per workspace, upsert on `workspace_id`, then reconcile counts. Send changes only. Backfill in batches. Follow `/automation-reliability`.

## 5. Make it useful to a rep
One alert with the account, what changed, why it matters and the owner. If reps ignore it for two weeks, fix the rule or turn it off.

**Status:** reference design. Confirm endpoints, limits and field names in current vendor docs.
