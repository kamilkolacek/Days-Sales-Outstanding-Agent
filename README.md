# dso-agent

[![tests](https://github.com/kamilkolacek/Days-Sales-Outstanding-Agent/actions/workflows/tests.yml/badge.svg)](https://github.com/kamilkolacek/Days-Sales-Outstanding-Agent/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![license](https://img.shields.io/badge/license-MIT-lightgrey)

**An open-source Claude Code agent that tells a CFO or controller why DSO moved and which accounts to act on.**

Part of an order-to-cash (O2C) agent series with [collections-agent](https://github.com/kamilkolacek/collections-agent), which ranks overdue accounts and drafts the emails. All data is synthetic, for the fictional **Lumina Streaming Co.**

> Python does the math. Claude explains it. A person approves it, and any later change cancels the approval.

![The DSO dashboard](docs/dashboard.png)

---

## Media

**[DSO Agent Step-by-Step Video](media/DSO-Agent-Step-by-Step-Video.mp4)** (2 minutes 8 seconds, 1080p, narrated): the agent working through one month-end read, step by step: loading and checking the data, tying AR to the general ledger, measuring DSO, the bridge, the accounts to act on, Claude's commentary and its six checks, and how approval works. The screens are generic mock-ups of the sample data, every figure comes from a fresh run of `python3 -m dso_agent analyze`, and the voice is Kokoro (Apache 2.0, open source) with an original music bed.

**<a href="media/DSO%20Agent%20Overview%20Video.mp4">DSO Agent Overview Video</a>** (45 seconds, 1080p, with music): the whole process on the sample data, from loading the data and tying AR to the ledger to the DSO bridge, the accounts to act on, Claude's commentary and the approval step. Every figure in it comes from the files in [`data/`](data/) and the run in [`examples/sample-run/`](examples/sample-run/).

---

## What it does

| | |
|---|---|
| **Measures DSO** | DSO, Best Possible DSO, Average Days Delinquent, Collection Effectiveness Index, AR aging and a six-month trend. |
| **Explains the change** | A bridge splits the change in DSO into sales volume and each customer's AR. The parts add up to the total. |
| **Names the accounts to act on** | The five largest past-due balances, with the days of DSO each is worth, the oldest item and any disputed amount. |
| **Writes the commentary** | Claude explains the story in plain words and recommends a next step for each account. |
| **Checks the total** | Compares total AR with the general ledger balance you enter, and flags any difference to the cent. |
| **Puts it on one page** | A single HTML file that opens in any browser and loads nothing from the internet. |

See a complete example, written by Claude with `/dso-run`, in [`examples/sample-run/`](examples/sample-run/): the [commentary](examples/sample-run/commentary.md), the [draft Claude wrote](examples/sample-run/commentary_draft.md) and [every number behind it](examples/sample-run/analysis.json). To open the [dashboard](examples/sample-run/dashboard.html) itself, download the repo first, because GitHub shows HTML files as code.

---

## 5-minute quickstart

New to this? [INSTRUCTIONS.md](INSTRUCTIONS.md) goes through each step, with fixes for common problems.

**You need:** Python 3.10+ and [Claude Code](https://docs.claude.com/en/docs/claude-code/overview). There are no packages to install.

```bash
# 1. Get the code
git clone https://github.com/kamilkolacek/Days-Sales-Outstanding-Agent.git
cd Days-Sales-Outstanding-Agent

# 2. Calculate everything
python3 -m dso_agent analyze
```

You'll see something like:

```
Run 2026-10-31_190838  (as of 2026-10-31)  ->  output/runs/2026-10-31_190838
  Total AR $2,939,942 | past due $1,655,927 (56%)
  DSO 74.4 | best possible 32.5 | average days delinquent 41.9
  Collection effectiveness 64.6% ($3,021,288 collected of $4,677,215 collectible)
  Total AR matches the general ledger
  ...
  Why DSO moved, 2026-09-30 to 2026-10-31
    Opening DSO                      69.06
    Sales volume                     +0.00
    Horizon Sports Network           +3.61   (past due +3.47, not yet due +0.14)
    ...
    Closing DSO                      74.36   (change +5.30)
```

```bash
# 3. Have Claude write the commentary
claude
> /dso-run
```

Claude reads the results, writes the commentary, checks it and adds it to `dashboard.html` in the run folder. Then it stops and waits for you.

```bash
# 4. Review it, then approve it in your own terminal
python3 -m dso_agent approve --by "Kamil Kolacek"
```

```bash
# 5. Run the tests
python3 -m unittest discover tests -v
```

---

## How it works

![How dso-agent works](docs/process.png)

### Claude never types a number

It writes a blank, and Python fills it in from the analysis, including the direction:

| Claude writes | The reader sees |
|---|---|
| `DSO {{dso.moved}} in the last month to {{dso}}.` | DSO rose 5.3 days in the last month to 74.4 days. |

### Six checks on every draft

A draft can't reach the dashboard until `python3 -m dso_agent validate` passes all of them:

| # | Check |
|---|---|
| K1 | It is marked as a draft, written by Claude, for this run |
| K2 | Every blank is a fact Python calculated |
| K3 | No number is typed by hand, in digits or in words |
| K4 | A customer's number follows that customer's name in the same sentence |
| K5 | All sections are there, every top account is named, and disputes, data gaps and any ledger difference are disclosed |
| K6 | No links, email addresses or HTML |

The checks can't judge whether a sentence is wise or true. That is the controller's job.

### Total AR is tied to the general ledger

DSO is only as good as the AR total behind it. You enter the ledger balance in [`data/gl_balance.csv`](data/gl_balance.csv), and Python compares it with the open invoices.

| Result | What happens |
|---|---|
| **Matches** | The dashboard says so |
| **Differs, even by a cent** | The dashboard shows both totals and the difference, and Claude has to disclose it |
| **Not entered** | The dashboard says the check wasn't done, and Claude has to disclose it |

You also see the result before you approve. A difference doesn't block approval, because the controller decides whether it matters. The agent doesn't look for the cause, and DSO always uses the open invoices.

### Approval that can't go stale

The dashboard says "Not yet approved" until a person runs `approve`. The command shows the commentary, asks the person to type the run ID, and stamps the dashboard with their name and the time.

- **Only listed people can approve.** They are in `APPROVERS` in [`dso_agent/config.py`](dso_agent/config.py). Sam Rivera is a made-up example. If you copy this repo, put your own name there.
- **Claude can't approve.** The command needs a person at a terminal, and the guard below blocks Claude from running it.
- **Any change cancels it.** The approval is saved with a fingerprint of the numbers, the commentary and the dashboard. If one changes, `validate` or `status` cancels the approval and the stamp comes off.
- **It leaves a record.** Each run has an `audit_log.jsonl`. Editing an earlier entry breaks the log, and the approval no longer counts.

### A guard on every command

Before Claude runs a terminal command, [`.claude/hooks/guard.py`](.claude/hooks/guard.py) reads the whole command and blocks it if it would:

| Blocked | Example |
|---|---|
| Approve a run or fake a terminal | `python3 -m dso_agent approve` |
| Change the data, results, settings or the guard itself | `sed -i ... data/ar_aging.csv` |
| Send anything out | `curl`, `mail`, `scp` |
| Undo a person's changes or publish a run | `git reset --hard`, `git add --force` |
| Do something the guard can't read | text piped into a shell |

Reading those files is fine, and a normal `/dso-run` isn't affected. The guard only applies to Claude, not to you. It is a safety net against mistakes, not a sandbox.

[HUMAN_IN_THE_LOOP.md](HUMAN_IN_THE_LOOP.md) lists who decides what, and what this version doesn't enforce.

---

## Metric definitions

| Metric | Definition |
|---|---|
| **DSO** | Total open AR ÷ credit sales in the last 90 days × 90 |
| **Best Possible DSO** | Current (not yet due) AR ÷ last-90-day sales × 90 |
| **Average Days Delinquent (ADD)** | DSO − Best Possible DSO |
| **Collection Effectiveness Index (CEI)** | (Beginning AR + sales − ending AR) ÷ (beginning AR + sales − ending current AR) × 100, over the same 90 days |
| **Bridge: sales volume** | Opening AR ÷ closing sales × 90, minus opening AR ÷ opening sales × 90 |
| **Bridge: each customer's AR** | (Closing balance − opening balance) ÷ closing sales × 90, split into past-due AR and AR not due yet |

DSO, Best Possible DSO and ADD use the same formulas and data as collections-agent, and a test checks that they match its published sample run. The windows and aging buckets are in [`dso_agent/config.py`](dso_agent/config.py).

**Good to know**

- **Two bridges.** One runs from last month-end, and one from the start of the six-month trend.
- **Sales volume is measured first.** This is a convention. Measuring it second would move a small amount between the two parts.
- **Accounts are ranked by past-due balance only.** For risk scores and a collections worklist, use collections-agent.
- **Undated partial payments.** The aging file doesn't say when a partial payment arrived, so it is treated as received before every date in the trend. One invoice is affected (INV-1018-202606, $60,000 paid). The bridge also shows the result if the money arrived after the opening date.

---

## Commands

| In Claude Code | What it does |
|---|---|
| `/dso-run` | Full run: calculate, write the commentary, check it, build the dashboard |
| `/dso-explain [question]` | Answers a question about the latest run or one customer |

| In a terminal | What it does |
|---|---|
| `python3 -m dso_agent analyze` | Calculates everything and writes a new run folder |
| `python3 -m dso_agent facts [words]` | Lists the numbers Claude can use, with their wording |
| `python3 -m dso_agent validate` | Checks the draft, fills in its numbers and updates the dashboard |
| `python3 -m dso_agent approve --by "Name"` | Records a person's approval of the latest run |
| `python3 -m dso_agent status` | Shows whether the run is approved, and cancels the approval if a file changed |

---

## The data

Twenty fictional B2B customers with 13 months of invoices and payments, as of **October 31, 2026**. The first four files are copied from collections-agent.

```
data/customer_master.csv    segment, terms, account owner
data/ar_aging.csv           open invoices as of 2026-10-31
data/payment_history.csv    paid invoices, Oct 2025 to Oct 2026
data/disputes.csv           open disputes
data/gl_balance.csv         general ledger AR balance, entered by a person (optional)
```

**To use your own data**, export the first four files with the same column names, enter your ledger balance in the fifth, and run `python3 -m dso_agent analyze --data path/to/folder`. Include at least nine months of invoices, because the oldest point on the trend looks back 90 days. Missing files, duplicate invoices, invalid dates, mixed currencies and similar problems stop the run with a clear message. Read the data note in [HUMAN_IN_THE_LOOP.md](HUMAN_IN_THE_LOOP.md) first.

---

## Repo layout

```
CLAUDE.md                    agent instructions and hard rules
INSTRUCTIONS.md              step-by-step setup, use and troubleshooting
HUMAN_IN_THE_LOOP.md         who decides what, and known limitations
CHANGELOG.md                 what changed
.claude/commands/            /dso-run and /dso-explain
.claude/hooks/guard.py       checks every command and file edit before Claude makes it
.claude/settings.json        what Claude may run and may not edit
dso_agent/                   Python engine: config, data, calc, bridge, accounts, ledger,
                             facts, commentary, dashboard, approval, audit, engine, cli
templates/commentary.md      outline of the commentary
data/                        synthetic inputs
docs/                        dashboard picture and process diagram
media/                       narrated step-by-step video and 45-second overview video
examples/sample-run/         a complete example run
client docs/                 memos, board presentation, dashboard, pitch deck and guide for clients
tests/                       automated tests
.github/workflows/tests.yml  runs the tests on Python 3.10 to 3.13
```

---

## Client docs

<a href="client%20docs/"><code>client docs/</code></a> holds consulting materials built from a fresh run on the sample data, each as a PDF: an executive memo to the CFO, a controls and risk memo, a board presentation, a two-page DSO dashboard, a client pitch deck with a 4-week pilot, and an overview and instructions guide. The decks are also editable PowerPoint.

---

## Disclaimer

Demo project with synthetic data. It's not accounting advice. Review the definitions with your controller before you use anything like this for real reporting.

MIT License · Built by [Kamil Kolacek](https://www.linkedin.com/in/kamil-kolacek) with Claude Code.
