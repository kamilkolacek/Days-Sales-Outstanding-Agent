---
run_id: 2026-10-31_190838
status: DRAFT
drafted_by: claude
---
## Summary

DSO {{dso.moved}} in the last month to {{dso}}. If nothing were past due it would be {{best_possible_dso}}, so {{days_delinquent}} of it is lateness. Collections are weakening: collection effectiveness {{effectiveness.moved}} to {{effectiveness}}. The largest single driver is Horizon Sports Network.

## Why DSO moved

- **Sales volume is not the cause.** Since {{last_month}} it {{month.sales_volume}}, and since {{trend_start}} it {{trend.sales_volume}}.
- **Last month:** Horizon Sports Network {{month.C-1018.effect}}, more than every other customer. Atlas Education Network was next and {{month.C-1008.effect}}, because more of its balance became past due.
- **Since {{trend_start}}:** DSO {{dso.moved_since_trend_start}}. Horizon Sports Network {{trend.C-1018.effect}}, Northwind Media Partners {{trend.C-1003.effect}} and Summit Airlines Inflight {{trend.C-1006.effect}}.
- **Northwind Media Partners has levelled off.** In the last month its balance {{month.C-1003.effect}}, but it still has a large amount past due.

## Accounts to act on

The top {{top_accounts_count}} accounts hold {{top_accounts_share}} of past-due AR.

- **Horizon Sports Network** owes {{account.C-1018.past_due}} past due, worth {{account.C-1018.dso_days}} of DSO, and its oldest item is {{account.C-1018.oldest}}. Recommended: finance leadership contacts the customer this week and asks for a dated payment plan.
- **Northwind Media Partners** owes {{account.C-1003.past_due}} past due, and its oldest item is {{account.C-1003.oldest}}. Recommended: the account owner agrees a payment date for the full balance.
- **Quantum Telecom** owes {{account.C-1011.past_due}} past due, but its oldest item is only {{account.C-1011.oldest}}. Recommended: confirm the payment is on its way before escalating.
- **Summit Airlines Inflight** has {{account.C-1006.past_due}} past due on a disputed invoice, but contests only {{account.C-1006.amount_disputed}} of it. Recommended: settle the pricing question, and ask whether the customer will pay the uncontested part now.
- **Sterling Cruise Lines** owes {{account.C-1015.past_due}} past due, and its oldest item is {{account.C-1015.oldest}}. Recommended: a routine reminder.

## Data gaps

- Horizon Sports Network has {{month.undated.amount}} of partial payments with no date in the data. If the money arrived after {{last_month}}, DSO {{month.undated.dso_moved}} in the last month and Horizon Sports Network {{month.C-1018.effect_if_received_later}}. It would still be the largest driver.
- The data shows which balances grew, not why customers paid late. The account owners need to confirm the reasons.
