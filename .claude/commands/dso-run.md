---
description: Full DSO run. Calculate the metrics, write the commentary, check every number, build the dashboard
---

Follow the hard rules in CLAUDE.md throughout.

1. **Analyze.** Run `python3 -m dso_agent analyze`. If it prints `DATA ERROR`, stop and report the
   problem. Do not fix the data.
2. **Read the facts.** Run `python3 -m dso_agent facts`. For one customer, add its ID.
   For dispute reasons, read `past_due_accounts` in `output/runs/<run_id>/analysis.json`.
3. **Write** `output/runs/<run_id>/commentary_draft.md` from `templates/commentary.md`. The run id is
   in `output/runs/LATEST`. Use a blank for every number.
4. **Validate.** Run `python3 -m dso_agent validate`. Fix every failure and run it again until it passes.
5. **Read** the finished `commentary.md`. Check that each sentence is true and makes sense with its
   numbers filled in. If not, fix the draft and validate again.
6. **Summarize** in under 8 lines: DSO and its change, the main driver, the first account to act on,
   any data gap, whether total AR matches the general ledger, and where `dashboard.html` is. Say that the controller needs to review it, then
   approve it in their own terminal with `python3 -m dso_agent approve --by "<name>"`. You can't run
   that command, so never try. Stop there.
