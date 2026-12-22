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

**3. Type `/dso-run`.** Claude calculates the numbers, writes the commentary, checks it and stops. If it asks permission to run a `python3 -m dso_agent` command, say yes.

**4. Open the dashboard.** Claude tells you where it is. Each run has its own folder in `output/runs/`:

| File | What it is |
|---|---|
| `dashboard.html` | The one-page report. Open it in any browser |
| `commentary.md` | The finished commentary on its own |
| `commentary_draft.md` | Claude's draft, with blanks where the numbers go |
| `analysis.json` | Every number behind the report |

**5. Review it before you share it.** Follow the checklist in [HUMAN_IN_THE_LOOP.md](HUMAN_IN_THE_LOOP.md#human-review-checkpoints).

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
2. Export the four files listed in [the README](README.md#the-data), with the same file and column names. Dates must look like `2026-10-31`.
3. Put them in a folder outside this repo, so they can't be published by accident.
4. In Claude Code, type: `Do a full DSO run using the data in path/to/folder`.

The results are saved in `output/`, which Git ignores.

## Change a setting

The windows, aging buckets and number of accounts shown are in [`dso_agent/config.py`](dso_agent/config.py). Edit it yourself, because Claude isn't allowed to, and get the controller's agreement first. Some tests check the published example, so they will fail after a change like this.

## Troubleshooting

| Problem | Fix |
|---|---|
| `python3: command not found` | Install Python 3.10 or newer from python.org. On Windows, try `python` instead of `python3` |
| `No module named dso_agent` | You're in the wrong folder. Go to the `Days-Sales-Outstanding-Agent` folder first |
| `DATA ERROR: ...` | The input data failed a check. The message says which file and what is wrong. Fix the data, don't bypass the check |
| `No runs yet` | Run `python3 -m dso_agent analyze` first |
| `No commentary yet` | Claude hasn't written the draft for this run. Type `/dso-run` in Claude Code |
| `FAIL: ... problem(s)` | The draft broke a rule. Claude normally fixes this itself. If not, ask it to fix the draft and validate again |
| The dashboard has no commentary | The draft hasn't passed the checks yet, or you ran `analyze` on its own |
| You want to check that everything works | Run `python3 -m unittest discover tests -v` |

## More

- [README.md](README.md): what the agent does, the checks and the metric definitions
- [HUMAN_IN_THE_LOOP.md](HUMAN_IN_THE_LOOP.md): who decides what, and known limitations
- [CLAUDE.md](CLAUDE.md): the rules Claude follows in this repo
- [examples/sample-run/](examples/sample-run/): a complete example

MIT License. See [LICENSE](LICENSE).
