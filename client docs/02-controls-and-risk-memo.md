# Controls and Risk Memo: DSO Agent

Dec 30, 2026 · Kamil Kolacek

**To:** [Client Name] Controller, Internal Audit and the Audit Committee
**From:** Kamil Kolacek
**Re:** Control design of the DSO agent ahead of a pilot

*This memo assesses control design only, on synthetic sample data for the fictional Lumina Streaming Co. It is not an audit opinion, and nothing here is accounting or credit advice.*

The DSO agent is a month-end reporting tool. It calculates DSO and the related metrics from an AR aging, a payment history, a customer master and a dispute log, ties total AR to a ledger balance a person enters, explains the change in DSO by customer, and has Claude draft commentary for a controller. Its main control idea is that Claude never writes a number: the draft holds blanks, Python fills every figure from the analysis, and six automated checks must pass before the commentary reaches the dashboard. Approval is a separate command that only a listed person can run at a terminal, and any later change to the numbers, commentary or dashboard cancels it. The agent cannot contact a customer, place a credit hold, settle a dispute, change the ledger or send the dashboard anywhere. The main residual risks are an approver's name that is typed rather than tied to a login, a ledger balance copied from the aging rather than the ledger, undated partial payments that can change the monthly story, and customer balances that are partly sent to an AI model when Claude writes.

## Where the agent sits in the close

The agent does not replace the AR subledger, the collections process or the controller's review. It adds a calculated, explained and approved DSO read at each month-end.

| Step | Who | What happens | Stops the run if |
| --- | --- | --- | --- |
| 1. Enter the ledger balance | Controller | Takes the AR balance from the trial balance and enters it in `gl_balance.csv` | Not entered: the run continues and says the check was not done |
| 2. Load and check data | Python | Reads the four input files and checks columns, dates, duplicates, currencies and the as-of date | Any file is missing or fails a check (DATA ERROR) |
| 3. Calculate | Python | DSO, best possible DSO, days delinquent, collection effectiveness, aging, six-month trend, two bridges, top past-due accounts | Not a stop |
| 4. Ledger tie-out | Python | Compares total open AR with the ledger balance to the cent | Not a stop; a difference is shown on the dashboard and before approval |
| 5. Commentary draft | Claude Code (`/dso-run`) | Writes the story and a recommended next step per account, with a blank for every number | Not a stop; output is a draft |
| 6. Validate | Python | Runs six checks (K1 to K6), fills in every number, adds the commentary to the dashboard | Any check fails: the draft does not reach the dashboard |
| 7. Approve | A listed approver, at a terminal | Reads the commentary, types the run ID, and the dashboard is stamped with name and time | The name is not on the approver list, or the command is not run by a person |
| 8. Act | Account owners, dispute owners, controller | Contact customers, settle disputes, decide on credit holds or write-offs | Outside the agent |

## Control matrix

| Objective | Risk | Control in the agent | Control the client adds | Evidence |
| --- | --- | --- | --- | --- |
| Complete and accurate inputs | A file is missing, duplicated, dated wrong or in mixed currencies | Input checks stop the run with a clear message; SHA-256 hash of every input saved with the run | AR team confirms the aging is the final month-end extract | analysis.json `input_hashes` |
| AR agrees to the ledger | DSO is calculated on an AR total that does not match the books | Total AR compared with the entered ledger balance to the cent; a difference or a missing balance is shown on the dashboard and before approval, and the commentary must disclose it | Controller enters the balance from the trial balance, not the aging, and explains any difference before approving | analysis.json `ledger`, dashboard banner |
| Correct calculation | A formula or window is wrong | Fixed definitions in code; 114 automated tests, including a match to collections-agent's published DSO figures and a cell-by-cell tie of the dashboard to the analysis | Controller confirms the definitions and windows at setup | Test suite, CI on Python 3.10 to 3.13 |
| Settings changed knowingly | A window, bucket or approver is changed without sign-off | Settings live in one file; Claude may not edit it; a hash of the settings is saved with every run | Controller signs off any change and records the new `policy_hash` | analysis.json `policy`, `policy_hash` |
| Numbers in the text are right | The commentary states a figure that is wrong or on the wrong customer | Claude writes blanks only; Python fills every number; checks reject typed digits and number words (K3), unknown blanks (K2), and a customer figure not next to that customer's name (K4) | Reviewer reads the finished commentary in full | commentary_draft.md, commentary.md |
| Disclosure | A dispute, undated payment or ledger difference is left out | Check K5 rejects a draft missing any section, top account, open dispute, data gap or ledger result | Reviewer checks the Data gaps section and gets missing dates | commentary.md |
| Authorization | Claude's draft is published as if reviewed | Separate `approve` command; only names in `APPROVERS`; requires a person at a terminal; Claude is blocked from running it | Approver is not the person who ran `/dso-run`; restrict who can edit the approver list | audit_log.jsonl, dashboard stamp |
| Approval stays valid | Numbers or text change after approval | Approval saves a fingerprint of analysis, commentary and dashboard; `validate` or `status` cancels it on any change | Run `status` just before sharing, and share only if it says APPROVED | audit_log.jsonl |
| Tamper-evident record | An earlier log entry is edited | Hash-chained audit log; an edited entry breaks the chain and the approval stops counting | Keep the audit code that `approve` prints in the close checklist, outside the repo | audit_log.jsonl, close checklist |
| No unauthorized action | A customer is contacted, an account held or a balance written off by the tool | No send code; recommendations only; a guard blocks network, email and file-transfer commands and edits to data, results and settings | Account owners and the controller act through existing processes | CLAUDE.md, .claude/hooks/guard.py |

## Segregation of duties

| Role | Does | Must not |
| --- | --- | --- |
| Controller (ledger) | Enters the AR balance from the trial balance | Copy the balance from the aging report |
| Preparer (AR analyst or FP&A) | Exports the input files, runs `/dso-run`, checks the draft passes validation | Approve the same run |
| Approver (controller or assistant controller on the list) | Reads the commentary and runs `approve` | Prepare the same run, or edit the approver list for themselves |
| Account owners | Confirm payment dates and reasons for late payment; contact customers | Change the AR data to improve DSO |
| Dispute owners and controller | Settle disputes, issue credits, decide on holds and write-offs | Delegate any of these to the agent |

## Data handling

| Step | Where it runs | What leaves the machine |
| --- | --- | --- |
| Data checks, calculations, bridge, ledger tie-out, validation, dashboard, approval | Locally, standard-library Python, no network calls, no API key | Nothing |
| Commentary (Claude Code `/dso-run` and `/dso-explain`) | Claude Code session on the same machine | The calculated facts: customer names, balances, days of DSO, account owners and dispute reasons. Sent to Anthropic's model under the client's Claude account terms. The facts hold no email addresses, but Claude Code can read any file in the folder it works in |

Customer balances and dispute details are commercially sensitive. Before real data goes through the commentary step, the client should confirm that its AI policy allows it. Real exports and run outputs belong in a folder outside the repository (the `output/` folder is ignored by Git) and never in the public copy.

## Audit trail

| Recorded today | File |
| --- | --- |
| Every figure, the settings, a hash of the settings and of each input file | analysis.json |
| The ledger balance entered, total AR and the difference | analysis.json `ledger` |
| Claude's draft with its blanks | commentary_draft.md |
| The finished commentary with every number filled in | commentary.md |
| Each analysis, validation, approval and cancellation, hash-chained | audit_log.jsonl |
| The one-page report with its approval stamp | dashboard.html |

## AI-specific risks

| Risk | How it could happen | Mitigation in the design | Residual risk |
| --- | --- | --- | --- |
| Wrong number in the text | Claude types or works out a figure | Claude may not type numbers; K2 and K3 reject the draft; Python fills each blank | Very low |
| Wrong conclusion | A sentence has the right number and the wrong meaning ("improved" when DSO rose) | Facts that move carry their own direction word; reviewer reads the finished text | A plausible but wrong reading that the reviewer accepts |
| Invented cause | Claude says why a customer paid late when the data does not show it | Rule in CLAUDE.md; commentary must say what the data cannot show | Not enforced by code; reviewer must check |
| Instructions hidden in data | A customer name or dispute reason contains text meant to steer Claude | Claude is told to treat data as data and stop; it cannot change numbers, approve or send | Low, since nothing is sent or decided automatically |
| Overstated certainty | A month's change depends on an undated payment | K5 requires the data gap to be disclosed, with the alternative figure | The reader may still quote the headline figure alone |

## Data points worked around in the sample

These do not change any figure in the agent's output, but a reader comparing documents should know them.

- **Summit Airlines Inflight's dispute appears as two amounts.** The run's `past_due_in_dispute` field is $114,411, the whole past-due invoice that carries a dispute. The dashboard and the commentary show the disputed amount, $18,000, from the dispute log. Both are correct for what they measure; these documents show both and call $96,411 the undisputed part. Atlas Education Network has the same pattern ($28,534 on the disputed invoice against an $8,400 claim).
- **The undated $60,000 partial payment** on invoice INV-1018-202606 changes October's rise from 5.3 to 3.8 days if it arrived after Sep 30. These documents use 5.3, as the run does, and state the alternative.
- **The sample run is not approved.** Its audit log shows the analysis only. Every document labels the commentary as a draft.
- **Credit limits are not tested by the agent.** Horizon Sports Network's open balance of $642,612 and Polaris Fitness Studios' $47,678 are above their credit limits in the customer master. These documents mention it as an observation from the data, not an agent finding.

## Gaps and remediation

| Gap | Status | Control now | Next step | Needed by |
| --- | --- | --- | --- | --- |
| Approver's name is typed, not tied to a login | Open | Name checked against the list; computer user recorded; approval logged | Tie approval to a login, or restrict who can run the approval step | Production |
| One approver is enough | Open | Approval needs a listed name | Add a second approval for runs that leave finance | Production |
| Ledger balance could be copied from the aging | Open | Instructions say to take it from the ledger | Controller attaches the trial balance line to the close checklist | Pilot |
| A change is noticed only when `validate` or `status` runs | Open | Both cancel a stale approval | Run `status` as a required step before sharing | Pilot |
| Undated partial payments | Data limitation | Shown with the alternative figure; must be disclosed | Include payment dates in the client's export | Pilot |
| Credit limits and risk scores not used | By design | Out of scope; collections-agent scores risk | Add a credit-limit flag, or read collections-agent's output alongside | Pilot |
| Guard does not cover connectors | Open | Rules in CLAUDE.md only | Disconnect email and chat connectors in the session that runs the agent | Pilot |
| Single currency, one AR ledger set | Open | Mixed currencies stop the run | Add FX handling if the client bills in more than one currency | Production |
