# Changelog

What changed in dso-agent, newest first. The layout follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased

Nothing has been released yet. These changes will make up version 0.1.0.

### Added

- **Client docs** (2026-12-30): `client docs/` holds an executive memo, a controls and risk memo, a board presentation, a two-page dashboard, a client pitch deck and an overview guide, with figures from a fresh run on the sample data.
- **Narrated step-by-step video** (2026-12-29): `media/DSO-Agent-Step-by-Step-Video.mp4`, about two minutes, beside the 45-second overview video. Every figure in it comes from a fresh run on the sample data.
- **Row-by-row dashboard tie-out** (2026-12-24): new tests read every table and headline off the dashboard and check each cell against the exact analysis entry it should show, so two figures that trade places are caught. The existing check only confirms each number appears somewhere in the analysis.
- **Stricter command guard** (2026-12-22): the guard hook now checks what every terminal command and script would change. It blocks changes to the data, results and settings, sending anything out, undoing a person's changes with Git, and commands it can't read. Reading files is still allowed.
- **General ledger check** (2026-12-22): enter the ledger balance in `gl_balance.csv`, and the agent compares it with total AR to the cent. A difference, or a missing balance, is shown on the dashboard and before approval, and the commentary has to disclose it.
- **Second approver** (2026-12-22): Kamil Kolacek, as controller, joins the made-up Sam Rivera on the approver list. Either one can approve a run.
- **Recorded approvals** (2026-12-22): `approve` saves who approved a run and when, and stamps the dashboard. `status` shows whether the approval still counts. Changing the numbers, commentary or dashboard cancels it. Claude can't approve.
- **Instructions** (2026-12-22): `INSTRUCTIONS.md` explains how to set up and run the agent, step by step, with troubleshooting.
- **README, process diagram and sample run** (2026-12-22): a full guide, a one-page picture of the workflow, and a complete example in `examples/sample-run/`. Tests check that the example still matches the code.
- **Human-in-the-loop policy** (2026-12-22): `HUMAN_IN_THE_LOOP.md` says who decides what, and what this version doesn't enforce.
- **Claude's commentary** (2026-12-22): Claude writes the text with blanks, and Python fills in every number. `validate` checks the draft and adds it to the dashboard. Includes `CLAUDE.md` and the `/dso-run` and `/dso-explain` commands.
- **This changelog** (2026-12-22).
- **Dashboard** (2026-12-22, [#1](https://github.com/kamilkolacek/Days-Sales-Outstanding-Agent/pull/1)): `analyze` also writes `dashboard.html`, one page with the four headline numbers, the bridge, the six-month trend, AR aging and the five largest past-due accounts.
- **DSO change bridge** (2026-12-22): splits the change in DSO into sales volume and each customer's AR, since last month-end and since the start of the trend. It also shows how an undated partial payment could change the result.
- **Metrics** (2026-12-22): DSO, Best Possible DSO, Average Days Delinquent, Collection Effectiveness Index, AR aging and a six-month trend. Tests check that the DSO figures match collections-agent.
- **Input checks** (2026-12-22): missing files, duplicate invoices, invalid dates, mixed currencies and similar problems stop the run with a clear message.
- **Synthetic data** (2026-12-22): the four CSV files from collections-agent, as of October 31, 2026.
- **Automated tests** (2026-12-22): run on every push, on Python 3.10 to 3.13.

### Changed

- **Claude's settings** (2026-12-22): removed rules that Claude Code ignored and warned about. The remaining rules still block edits to the data, results and settings.
- **Disputes** (2026-12-22): the dashboard now shows the amount a customer actually disputes, not the full balance of the disputed invoice.
