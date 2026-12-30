# Executive Memo: Why DSO Rose to 74.4 Days, and Where the Cash Is

Dec 30, 2026 · Kamil Kolacek

**To:** Chief Financial Officer, Lumina Streaming Co.
**From:** Kamil Kolacek
**Re:** DSO at Oct 31, 2026: what moved it, the accounts to act on, and decisions needed

*Illustrative memo. Lumina Streaming Co., its customers, account owners and every figure below come from the synthetic sample data in this repository. It is written as of the Oct 31, 2026 month-end. The agent's commentary for this run has not been approved by a controller. Nothing here is accounting or credit advice.*

Days sales outstanding reached 74.4 days at Oct 31, 2026, up 5.3 days in October and 18.9 days since May 31. Sales did not cause it: 90-day sales were $3.56M at both ends of the period, while receivables grew $745,843 to $2,939,942. Best possible DSO, the level if every customer paid on time, held at 32.5 days, so the whole increase is lateness. Average days delinquent rose from 23.0 to 41.9 days, and 56% of receivables are now past due. One customer, Horizon Sports Network, explains 3.61 of October's 5.3 days and 9.11 of the 18.9 days since May. Total AR ties to the general ledger to the cent.

## How DSO moved

| Month-end | Total AR | Past due | DSO | Best possible | Days delinquent | Collection effectiveness |
| --- | --- | --- | --- | --- | --- | --- |
| May 31, 2026 | $2,194,099 | 41% | 55.5 | 32.5 | 23.0 | 80.6% |
| Jun 30, 2026 | $2,130,537 | 43% | 53.5 | 30.7 | 22.8 | 81.0% |
| Jul 31, 2026 | $2,136,276 | 40% | 53.8 | 32.1 | 21.7 | 80.6% |
| Aug 31, 2026 | $2,388,570 | 47% | 60.3 | 32.0 | 28.3 | 76.0% |
| Sep 30, 2026 | $2,730,484 | 53% | 69.1 | 32.2 | 36.9 | 68.8% |
| **Oct 31, 2026** | **$2,939,942** | **56%** | **74.4** | **32.5** | **41.9** | **64.6%** |

- **The turn came in August.** DSO was flat at 53 to 56 days through July, then rose in each of the last three months.
- **Collections are slowing, not billing terms.** Collection effectiveness fell from 80.6% in May to 64.6% in October: of $4,677,215 that could have been collected in the last 90 days, $3,021,288 was.
- **Balances are ageing.** $90,157 is now more than 90 days late and $288,019 is 61 to 90 days late. In May, nothing was more than 60 days late.
- **What a day is worth.** At current sales, each day of DSO holds about $39,500 of cash in receivables. October's rise tied up $209,458 more.

## What drove the change

| Driver | October (since Sep 30) | Since May 31 |
| --- | --- | --- |
| Sales volume | 0.00 days | +0.04 days |
| Horizon Sports Network | +3.61 | +9.11 |
| Northwind Media Partners | -0.02 | +4.48 |
| Summit Airlines Inflight | +0.23 | +2.88 |
| Atlas Education Network | +0.70 | +0.67 |
| Polaris Fitness Studios | +0.25 | +0.71 |
| Quantum Telecom | +0.21 | -0.37 |
| All other customers, and rounding | +0.32 | +1.39 |
| **Change in DSO** | **+5.30** | **+18.91** |

The bridge splits each change into sales volume and each customer's receivables, and the parts add up to the total. Three customers explain 16.5 of the 18.9 days since May. Northwind Media Partners drove the summer rise but was flat in October. In October, Horizon Sports Network's growth was almost all past due (3.47 of its 3.61 days).

**One caution on October.** A $60,000 partial payment from Horizon Sports Network has no receipt date in the AR file. The agent treats it as received before Sep 30. If it arrived later, October's rise is 3.8 days, not 5.3, and Horizon's share is 2.10 days. The receipt date should be confirmed before the October figure is reported outside finance.

## The accounts to act on

Five customers hold $1,375,436, or 83%, of the $1,655,927 past due. Days of DSO is how far DSO would fall if that past-due balance were collected.

| Customer | Past due | Days of DSO | Oldest item | Dispute | Owner | Recommended next step |
| --- | --- | --- | --- | --- | --- | --- |
| Horizon Sports Network | $499,709 | 12.64 | 107 days late | None recorded | Marcus Lee | Confirm why it is unpaid and get a committed date; controller to consider a credit review |
| Northwind Media Partners | $371,387 | 9.39 | 37 days late | None recorded | Priya Shah | Confirm a payment date and whether invoice approval is held up |
| Quantum Telecom | $296,269 | 7.49 | 1 day late | None recorded | Marcus Lee | Check whether payment is scheduled before treating it as a collection issue |
| Summit Airlines Inflight | $114,411 | 2.89 | 77 days late | $18,000 claimed on one invoice | Marcus Lee | Check the contract rate; ask for the undisputed $96,411 |
| Sterling Cruise Lines | $93,661 | 2.37 | 4 days late | None recorded | Priya Shah | Confirm the expected payment date |

- **Horizon Sports Network is the priority.** It holds 30% of past-due AR, its oldest item is 107 days late, and its total open balance of $642,612 is above the $400,000 credit limit in the customer master. The agent does not test credit limits; this comes from the same data.
- **Summit Airlines' dispute is small against the balance.** The whole $114,411 past-due invoice is flagged as in dispute, but the claim on it is $18,000 (billed at list rate rather than the 15% lower contract rate).
- **Two smaller disputes sit outside the top five.** Atlas Education Network claims an $8,400 outage credit against $55,494 past due, and Ironwood Gyms disputes $10,827, its whole past-due balance, over a streaming outage. Open claims total $37,227.

## Decisions needed

1. **Horizon Sports Network.** Have the account owner get a committed payment date this week, and decide whether to put the account on credit review. Placing a credit hold is the controller's call, not the agent's.
2. **The undated $60,000.** Confirm when the partial payment on invoice INV-1018-202606 arrived, so October's change is reported as either 5.3 or 3.8 days.
3. **Disputes.** Have the contract rate on Summit Airlines checked and collect the undisputed balance; confirm whether the Atlas and Ironwood outage credits are owed.
4. **Approve the commentary.** A controller reviews the agent's commentary for this run and approves it in the agent's own approval step before the dashboard goes beyond finance.
5. **Going forward.** Run the agent at each month-end close, after the ledger balance is entered, and review the bridge alongside collections-agent's worklist.

## How this was produced

The open-source DSO agent calculated every figure from four synthetic files (customer master, open AR at Oct 31, 13 months of paid invoices, and open disputes) and compared total AR with the ledger balance a person entered. Python did the arithmetic; Claude wrote commentary in which every number is filled in by Python and checked. Every figure here comes from a fresh run of `python3 -m dso_agent analyze` (`analysis.json`), which matches the repository's published sample run; the credit limit comes from `customer_master.csv`. Nothing was sent to a customer or to anyone outside finance.
