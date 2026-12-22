# dso-agent

**A Claude Code agent that tells a CFO or controller why DSO moved and which accounts to act on.** Python calculates every number, Claude explains them, and a person approves before anything is shared.

Part of an order-to-cash (O2C) agent series with [collections-agent](https://github.com/kamilkolacek/collections-agent). All data is synthetic, for the fictional **Lumina Streaming Co.**

> **In progress.** Working today: the metrics. Still to come: the DSO change bridge, dashboard, commentary and sample run.

## Try it

You need Python 3.10+. There are no packages to install.

```bash
python3 -m dso_agent analyze               # calculate the metrics
python3 -m unittest discover tests -v      # run the tests
```

## Metric definitions

| Metric | Definition |
|---|---|
| **DSO** | Total open AR ÷ credit sales in the last 90 days × 90 |
| **Best Possible DSO** | Current (not yet due) AR ÷ last-90-day sales × 90 |
| **Average Days Delinquent (ADD)** | DSO − Best Possible DSO |
| **Collection Effectiveness Index (CEI)** | (Beginning AR + sales − ending AR) ÷ (beginning AR + sales − ending current AR) × 100, over the same 90 days |

DSO, Best Possible DSO and ADD use the same formulas and data as collections-agent, and a test checks that they match its published sample run.

**Known limitation:** the aging file has no date for partial payments, so they are treated as received before every date in the trend. One invoice is affected (INV-1018-202606, $60,000 paid), which can understate past AR balances by up to that amount.

MIT License
