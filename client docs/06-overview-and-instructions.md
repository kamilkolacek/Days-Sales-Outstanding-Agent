# Overview and Instructions: DSO Agent

Dec 30, 2026 · Kamil Kolacek

*A guide for the team that runs the agent at each month-end: what it does, what to prepare, how to run it, how to review what it produces and how the read reaches the CFO. Every example uses the synthetic sample data for the fictional Lumina Streaming Co.*

## What it is

The DSO agent tells a CFO or controller why days sales outstanding moved and which accounts to act on. It measures DSO and the metrics around it, splits the change into sales volume and each customer's receivables, ties total AR to the general ledger, and puts everything on one dashboard with commentary a controller approves.

- **Python does the math**: DSO, best possible DSO, average days delinquent, collection effectiveness, aging, a six-month trend, the bridge, the top past-due accounts and the ledger tie-out. Same answer to the cent every time.
- **Claude Code writes the words**: the story behind the change and a recommended next step for each account, with a blank wherever a number goes. Python fills every blank and checks the draft.
- **People decide**: a listed approver reviews and approves the commentary, account owners contact customers, and the controller decides on disputes, credit holds and write-offs.

## Who does what each month

| Role | Each month |
| --- | --- |
| Controller | Enters the AR balance from the trial balance; explains any difference from total AR |
| Preparer (AR analyst or FP&A) | Exports the four input files, runs `/dso-run`, makes sure the draft passes validation |
| Approver (a name on the approver list) | Reads the dashboard and commentary, then runs `approve` in a normal terminal |
| Account owners | Confirm payment dates and the reasons behind late balances |
| Controller and dispute owners | Settle disputes, decide on credit reviews, holds and write-offs |

## When to run it

Run it once a month, after the AR subledger is closed for the month and the ledger balance is final. On the sample, the as-of date is Oct 31, 2026.

## What to prepare

All inputs are CSV files. On a real engagement they live in a folder outside the repository.

| File | What it holds | Where it usually comes from |
| --- | --- | --- |
| `customer_master.csv` | Customer, segment, credit limit, payment terms, account owner | The ERP or CRM customer record |
| `ar_aging.csv` | Every open invoice at the month-end: dates, original and open amount, currency | The AR aging report |
| `payment_history.csv` | Paid invoices for at least nine months: invoice and paid dates and amounts | The ERP's cash application history |
| `disputes.csv` | Open disputes: invoice, reason, amount, owner | The dispute or deduction log |
| `gl_balance.csv` | The AR balance per ledger account at the same date | The trial balance, entered by the controller |

The first four files use the same columns as collections-agent, so one export serves both. If the ledger balance file is left out, the run still works but the dashboard says AR was not checked.

## How to run it

You need Python 3.10 or later and Claude Code. There is nothing to install.

```
# 1. Get the code
git clone https://github.com/kamilkolacek/Days-Sales-Outstanding-Agent.git
cd Days-Sales-Outstanding-Agent

# 2. Full run: calculate, write the commentary, check it, build the dashboard
claude
> /dso-run

# 3. Review, then approve in a normal terminal (not in Claude Code)
python3 -m dso_agent approve --by "Your Name"

# 4. Just before sharing, confirm the approval still stands
python3 -m dso_agent status
```

For a client's own files, type in Claude Code: `Do a full DSO run using the data in path/to/folder`. To calculate without commentary, run `python3 -m dso_agent analyze`. To ask a question about the latest run, type `/dso-explain` and the question.

## What it writes

Each run gets its own folder in `output/runs/`.

| File | Read it for |
| --- | --- |
| `dashboard.html` | Start here. One page: four headline numbers, the ledger result, the commentary, both bridges, the trend, aging and the accounts to act on. Opens offline in any browser |
| `commentary.md` | The finished commentary with every number filled in |
| `commentary_draft.md` | Claude's draft, with a blank where each number goes |
| `analysis.json` | Every number behind the report, with the settings and a fingerprint of each input file |
| `audit_log.jsonl` | Each analysis, validation, approval and cancellation. Never edit it |

On the sample, the run reads: DSO 74.4 days (+5.3 in the month), best possible DSO 32.5, average days delinquent 41.9, collection effectiveness 64.6%, total AR $2,939,942 matching the ledger, and Horizon Sports Network the main driver at +3.61 days.

## How to review

Work in this order before approving.

1. **Ledger result.** The banner at the top must say total AR matches the ledger. If it shows a difference, find the reason (unapplied cash, credit memos, manual entries, cut-off) before going on. If it says not checked, enter the balance and run again.
2. **Headline numbers.** Check that DSO moved for the reason the dashboard gives: if best possible DSO is flat and days delinquent rose, the change is lateness, not terms or sales.
3. **Bridge.** Check that the named customers make sense to the account owners. The parts add up to the total change, with any rounding shown.
4. **Data gaps.** Read the Data gaps section in full. On the sample, a $60,000 partial payment has no date; if it arrived after Sep 30, October's rise is 3.8 days, not 5.3. Get the date from the cash team.
5. **Accounts to act on.** Read each recommended next step with the account owner. Note the difference between the past-due amount on a disputed invoice and the amount actually claimed (Summit Airlines Inflight: $114,411 past due, $18,000 claimed).
6. **Whole commentary.** Read it end to end. The checks prove each number is right and on the right customer; they cannot prove the sentence is wise.
7. **Approve.** Run `approve` with your name, type the run ID when asked, and copy the audit code it prints into the close checklist.

## What the checks do

| Check | A draft fails if |
| --- | --- |
| K1 | It is not marked as Claude's draft for this run |
| K2 | A blank names a fact Python did not calculate |
| K3 | A number is typed by hand, in digits or in words |
| K4 | A customer's number is not in the same sentence as that customer's name |
| K5 | A section, a top account, an open dispute, a data gap or the ledger result is missing |
| K6 | It contains a link, an email address or HTML |

## How the read reaches the CFO

The agent stops at an approved dashboard. Outside the agent, the controller:

1. Runs `status` and shares the dashboard only if it says APPROVED. A copy shared earlier keeps its stamp even if the run later changes.
2. Sends account follow-ups through the normal collections process; collections-agent can rank the overdue accounts and draft the emails for a person to send.
3. Decides on credit reviews, holds, dispute credits and write-offs through the company's own approval path.

## Setting it up for a new client

1. Map the client's exports to the five input files, with the same column names and dates written as 2026-10-31.
2. Agree the definitions and settings with the controller: the 90-day window, the aging buckets, the number of top accounts and the approver list, all in `dso_agent/config.py`. Changing them means editing the published sample tests.
3. Run the last closed month and walk the dashboard with the controller and the AR lead before going live.
4. Keep real data and outputs in a private location; never commit them to the public repository.

## Limits

- It does not contact customers, place holds, settle disputes, write off balances or change the ledger.
- It ranks accounts by past-due balance only; risk scores and a worklist come from collections-agent.
- It does not test credit limits.
- It treats an undated partial payment as received before every date in the trend, and shows the alternative.
- The approver's name is typed, not tied to a login, and one approver is enough.
