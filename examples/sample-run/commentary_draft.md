---
run_id: 2026-10-31_193349
status: DRAFT
drafted_by: claude
---
## Summary

As of {{as_of}}, DSO {{dso.moved}} in the last month to {{dso}}, and it {{dso.moved_since_trend_start}} since {{trend_start}}. The increase comes mainly from late payment rather than billing terms or sales: average days delinquent {{days_delinquent.moved}} to {{days_delinquent}}, while best possible DSO is {{best_possible_dso}}. Horizon Sports Network is the main driver, and its balance {{month.C-1018.effect}} to DSO in the last month. Part of the monthly increase depends on undated payments, described under Data gaps.

## Why DSO moved

- Sales volume {{month.sales_volume}} on the change since {{last_month}}, so the movement comes from what customers owe.
- Since {{last_month}}, Horizon Sports Network {{month.C-1018.effect}}, of which its past-due balance {{month.C-1018.effect_past_due}}.
- Atlas Education Network {{month.C-1008.effect}} over the same month, again mainly through past-due balance.
- Since {{trend_start}}, Horizon Sports Network {{trend.C-1018.effect}}, Northwind Media Partners {{trend.C-1003.effect}} and Summit Airlines Inflight {{trend.C-1006.effect}}.
- Northwind Media Partners is part of the longer trend but not of the latest month, when its balance {{month.C-1003.effect}} from DSO.
- Collection effectiveness {{effectiveness.moved}} in the last month to {{effectiveness}}, which points the same way.

## Accounts to act on

The top accounts hold {{top_accounts_share}} of past-due AR. The next steps below are recommendations for a person to decide on.

- **Horizon Sports Network:** {{account.C-1018.past_due}} past due, oldest item {{account.C-1018.oldest}}, with no dispute recorded. Recommended: Marcus Lee confirms why the balance is still unpaid and whether there is a committed payment date, and the controller considers whether a credit review is needed.
- **Northwind Media Partners:** {{account.C-1003.past_due}} past due, oldest item {{account.C-1003.oldest}}, with no dispute recorded. Recommended: Priya Shah confirms a payment date and asks whether anything is holding up approval of the invoices.
- **Quantum Telecom:** {{account.C-1011.past_due}} past due, oldest item {{account.C-1011.oldest}}, with no dispute recorded. Recommended: Marcus Lee checks whether payment has arrived or is scheduled before treating this as a collection problem.
- **Summit Airlines Inflight:** {{account.C-1006.past_due}} past due, oldest item {{account.C-1006.oldest}}; the disputed amount is {{account.C-1006.amount_disputed}}, a claim that the invoice used list rate instead of the contract rate. Recommended: Marcus Lee has the contract rate checked and asks for payment of the undisputed amount.
- **Sterling Cruise Lines:** {{account.C-1015.past_due}} past due, oldest item {{account.C-1015.oldest}}, with no dispute recorded. Recommended: Priya Shah confirms the expected payment date.

Open disputes outside the top accounts:

- Atlas Education Network has {{account.C-1008.amount_disputed}} in dispute over a service credit for a September platform outage, on a past-due balance of {{account.C-1008.past_due}}. Recommended: Dana Ortiz confirms whether the credit is owed and follows up on the undisputed amount.
- Ironwood Gyms disputes {{account.C-1014.amount_disputed}}, against a past-due balance of {{account.C-1014.past_due}}, citing a streaming outage at its locations. Recommended: Tom Becker has the outage confirmed before any further collection step.

## Data gaps

- Partial payments of {{month.undated.amount}} have no date. If they arrived after {{last_month}}, DSO {{month.undated.dso_moved}} in the month instead of the figure above, and Horizon Sports Network {{month.C-1018.effect_if_received_later}}. Someone needs to confirm the receipt dates.
- The data shows whose balance grew, not why customers paid late. Account owners need to confirm the reasons.
- A missing dispute record does not prove that an invoice is uncontested.
