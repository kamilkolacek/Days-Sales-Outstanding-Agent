# dso-agent

**A Claude Code agent that tells a CFO or controller why DSO moved and which accounts to act on.** Python calculates every number, Claude explains them, and a person approves before anything is shared.

Part of an order-to-cash (O2C) agent series with [collections-agent](https://github.com/kamilkolacek/collections-agent). All data is synthetic, for the fictional **Lumina Streaming Co.**

> **In progress.** Working today: the metrics, the DSO change bridge, the dashboard and Claude's commentary. Still to come: the full README, process diagram and sample run.

## Try it

You need Python 3.10+. There are no packages to install.

```bash
python3 -m dso_agent analyze               # calculate everything and write the dashboard
python3 -m unittest discover tests -v      # run the tests
```

`analyze` creates a folder in `output/runs/` with `analysis.json` (every number) and `dashboard.html` (open it in any browser).

![The DSO dashboard](docs/dashboard.png)

To add Claude's commentary, open the folder in [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) and run `/dso-run`. Use `/dso-explain` to ask a question about the latest run.

## How the commentary stays accurate

Claude never types a number. It writes a blank, and Python fills it in from the analysis:

| Claude writes | The reader sees |
|---|---|
| `DSO {{dso.moved}} in the last month to {{dso}}.` | DSO rose 5.3 days in the last month to 74.4 days. |

`python3 -m dso_agent validate` rejects a draft that has a typed number, an unknown blank, a number on the wrong customer, a missing top account, or an undisclosed dispute or data gap. It can't judge whether a sentence is wise or complete, so a controller reviews the commentary before anyone shares it.

## Metric definitions

| Metric | Definition |
|---|---|
| **DSO** | Total open AR ÷ credit sales in the last 90 days × 90 |
| **Best Possible DSO** | Current (not yet due) AR ÷ last-90-day sales × 90 |
| **Average Days Delinquent (ADD)** | DSO − Best Possible DSO |
| **Collection Effectiveness Index (CEI)** | (Beginning AR + sales − ending AR) ÷ (beginning AR + sales − ending current AR) × 100, over the same 90 days |

DSO, Best Possible DSO and ADD use the same formulas and data as collections-agent, and a test checks that they match its published sample run.

## The DSO change bridge

The bridge explains the change in DSO between two dates, in days. It runs twice: against last month-end, and against the start of the six-month trend.

| Part | How it is calculated |
|---|---|
| **Sales volume** | Opening AR ÷ closing sales × 90, minus opening AR ÷ opening sales × 90 |
| **Each customer's AR** | (Closing balance − opening balance) ÷ closing sales × 90, split into past-due AR and AR not due yet |

The parts add up to the total change exactly, and tests check this for every pair of months in the trend. Sales volume is measured first, which is a convention: measuring it second would move a small amount between the two parts.

**Known limitation:** the aging file has no date for partial payments, so they are treated as received before every date in the trend. One invoice is affected (INV-1018-202606, $60,000 paid), which can understate past AR balances by up to that amount. The bridge also reports what the change would be if the payment had arrived after the opening date.

## Accounts to act on

The dashboard lists the five largest past-due balances. It shows how many days of DSO each is worth, how old the oldest item is, and how much the customer disputes. This ranks by balance only. For risk scores and a collections worklist, use collections-agent.

Changes are listed in [CHANGELOG.md](CHANGELOG.md).

MIT License
