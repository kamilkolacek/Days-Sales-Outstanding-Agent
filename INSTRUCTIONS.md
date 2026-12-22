# Instructions: DSO Agent

How to set up and run the agent, step by step. You don't need to know Python. For how it works, see the [README](README.md).

## Before you start

- Python 3.10 or newer. Type `python3 --version` in a terminal to check.
- [Claude Code](https://docs.claude.com/en/docs/claude-code/overview)
- Git

There are no packages to install. All data in this repo is synthetic.

## Run it

**1. Get the code.** You only do this once.

```bash
git clone https://github.com/kamilkolacek/Days-Sales-Outstanding-Agent.git
cd Days-Sales-Outstanding-Agent
```

**2. Start Claude Code** in that folder:

```bash
claude
```

If it asks whether you trust the folder, say yes. The guard that keeps Claude away from the data and approvals only works in a trusted folder.

**3. Type `/dso-run`.** Claude calculates the numbers, writes the commentary, checks it and stops. If it asks permission to run a `python3 -m dso_agent` command, say yes.

**4. Open the dashboard.** Claude tells you where it is. Each run has its own folder in `output/runs/`:

| File | What it is |
|---|---|
| `dashboard.html` | The one-page report. Open it in any browser |
| `commentary.md` | The finished commentary on its own |
| `commentary_draft.md` | Claude's draft, with blanks where the numbers go |
| `analysis.json` | Every number behind the report |
| `audit_log.jsonl` | The record of approvals. Don't edit it |

**5. Review it before you share it.** Follow the checklist in [HUMAN_IN_THE_LOOP.md](HUMAN_IN_THE_LOOP.md#human-review-checkpoints).

**6. Approve it.** Open a normal terminal in the same folder, not Claude Code, and run:

```bash
python3 -m dso_agent approve --by "Kamil Kolacek"
```

It shows the commentary and asks you to type the run ID. The dashboard then shows who approved it and when. Keep the code it prints with your records.

Use a name listed in `APPROVERS` in [`dso_agent/config.py`](dso_agent/config.py). If you copied this repo, put your own name there first.

**7. Check again just before you share it.** If anything changed after the approval, this cancels it and tells you what changed:

```bash
python3 -m dso_agent status
```

## Ask a question

In Claude Code, type `/dso-explain` and your question:

```
/dso-explain Why did Horizon Sports Network add so much?
```

## Run it without Claude

This gives you the dashboard with every number and chart, but no commentary:

```bash
python3 -m dso_agent analyze
```

## Use your own data

1. Read the [data note](HUMAN_IN_THE_LOOP.md#data-note) first.
2. Export the first four files listed in [the README](README.md#the-data), with the same file and column names. Dates must look like `2026-10-31`.
3. Put them in a folder outside this repo, so they can't be published by accident.
4. Enter the ledger balance in the same folder, as shown below.
5. In Claude Code, type: `Do a full DSO run using the data in path/to/folder`.

The results are saved in `output/`, which Git ignores.

## Enter the general ledger balance

The agent compares total AR with your ledger. Copy [`data/gl_balance.csv`](data/gl_balance.csv) and change the date and the balance:

```
as_of_date,gl_account,gl_balance,currency
2026-10-31,1200 Accounts receivable,2939942.04,USD
```

- **Take the balance from the ledger itself,** for example the trial balance. If you copy the total from the aging report, the check proves nothing.
- **Use the same date as the AR aging.** The run stops if the dates differ.
- **If AR is in more than one ledger account,** add a row for each. The agent adds them up.
- **Enter it yourself.** Claude isn't allowed to.

If you leave the file out, the run still works, but the dashboard says total AR wasn't checked.

If there is a difference, find the reason before you approve. Common ones are unapplied cash, credit memos, manual journal entries and invoices posted after the cut-off.

## Change a setting

The windows, aging buckets, number of accounts shown and approvers are in [`dso_agent/config.py`](dso_agent/config.py). Edit it yourself, because Claude isn't allowed to, and get the controller's agreement first. Some tests check the published example, so they will fail after a change like this.

## Troubleshooting

| Problem | Fix |
|---|---|
| `python3: command not found` | Install Python 3.10 or newer from python.org. On Windows, try `python` instead of `python3` |
| `No module named dso_agent` | You're in the wrong folder. Go to the `Days-Sales-Outstanding-Agent` folder first |
| `DATA ERROR: ...` | The input data failed a check. The message says which file and what is wrong. Fix the data, don't bypass the check |
| `Total AR does not match the general ledger` | The ledger and the open invoices have different totals. Find the reason, correct whichever is wrong, and start a new run |
| `No runs yet` | Run `python3 -m dso_agent analyze` first |
| `No commentary yet` | Claude hasn't written the draft for this run. Type `/dso-run` in Claude Code |
| `FAIL: ... problem(s)` | The draft broke a rule. Claude normally fixes this itself. If not, ask it to fix the draft and validate again |
| `Blocked by .claude/hooks/guard.py` | Claude tried something only a person may do. If it really is needed, do it yourself in a normal terminal |
| `... is not an authorized approver` | Use a name from `APPROVERS` in `dso_agent/config.py`, or add yours there |
| `'approve' must be run by a person` | Run it in a normal terminal, not through Claude Code |
| `APPROVAL CANCELLED` or `CANCELLED` | Something changed after the approval. Review the run and approve it again |
| `The commentary or dashboard doesn't match` | Run `python3 -m dso_agent validate`, review the result, then approve |
| `analysis.json was edited` or `LOG BROKEN` | The run can't be trusted any more. Start a new one with `/dso-run` |
| The dashboard has no commentary | The draft hasn't passed the checks yet, or you ran `analyze` on its own |
| You want to check that everything works | Run `python3 -m unittest discover tests -v` |

## More

- [README.md](README.md): what the agent does, the checks and the metric definitions
- [HUMAN_IN_THE_LOOP.md](HUMAN_IN_THE_LOOP.md): who decides what, and known limitations
- [CLAUDE.md](CLAUDE.md): the rules Claude follows in this repo
- [examples/sample-run/](examples/sample-run/): a complete example

MIT License. See [LICENSE](LICENSE).
