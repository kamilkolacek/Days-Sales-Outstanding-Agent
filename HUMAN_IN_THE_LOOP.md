# Human-in-the-Loop Policy: DSO Agent

## Purpose

This document says where a person must review or approve work in DSO Agent, and what the agent must never do on its own.

## Scope

The calculation engine (`dso_agent`) and the Claude Code workflow that writes the DSO commentary.

## Decision authority

| Decision | Agent alone? | Human required |
|---|---|---|
| Calculate DSO, the bridge, aging and the other metrics | Yes | None |
| Enter the general ledger balance (`gl_balance.csv`) | No | Controller, from the ledger itself |
| Accept or explain a difference between total AR and the ledger | No, it only flags it | Controller |
| Write the commentary | Yes, as a draft | An approver from `config.APPROVERS` reviews it and runs `approve` |
| Share the dashboard or commentary with a CFO or anyone else | No | Controller |
| Contact a customer or agree a payment plan | Recommendation only | Account owner |
| Settle a dispute or issue a credit | Recommendation only | Dispute owner and controller |
| Place a credit hold | No | Controller |
| Write off a balance | No | Controller / CFO |
| Change a definition, window, aging bucket or approver (`config.py`) | No | Controller sign-off; the change shows in `policy_hash` |

## What the agent must never do autonomously

1. Type or calculate a number in the commentary.
2. Mark its own commentary as approved.
3. Send or share the commentary or the dashboard.
4. State why a customer paid late when the data doesn't show it.
5. Leave out an open dispute on a top account, an undated payment, or a difference from the general ledger.
6. Change the data, the results, the metric definitions or its own settings.

## How this is enforced

| Rule | Enforced by |
|---|---|
| No typed numbers | `validate` rejects digits and number words; Python fills in every figure |
| Numbers on the right customer | `validate` checks that each customer's figure follows that customer's name |
| Disputes and data gaps disclosed | `validate` rejects a draft that leaves them out |
| Ledger differences disclosed | Python compares the totals to the cent; the dashboard and `approve` show the result; `validate` rejects a draft that leaves out a difference or a missing check |
| No approval by the agent | Settings deny rule, `.claude/hooks/guard.py`, the approver list, and a check that a person is at the terminal |
| Approvals stay true | Each one is logged with a SHA-256 fingerprint of the numbers, commentary and dashboard; `validate` and `status` cancel it if any of them changed |
| No sending | There is no send code in the repo, and `.claude/hooks/guard.py` blocks network, email and file-transfer commands |
| Data, results, settings and the guard are protected | Deny rules in `.claude/settings.json` for file edits, and `.claude/hooks/guard.py` for terminal commands and scripts |
| No invented causes, sound advice | **Not enforced by code.** Instructions in `CLAUDE.md`, and the controller's review |

## Known limitations

- **The approver's identity isn't verified.** The command checks the name against the list and records the computer user, but it has no password. Anyone at that terminal could type an approver's name.
- **A change is noticed when `validate` or `status` runs,** not at the moment it happens. A copy of the dashboard that was already shared keeps its approval stamp. Run `status` just before you share it.
- **Someone with full access could rebuild the whole audit log.** Keep the audit log code that `approve` prints somewhere else, such as in the close checklist. A rebuilt log won't match it.
- **One approver is enough.** There is no two-person rule.
- **The guard hook is a safety net, not a sandbox.** It catches mistakes and shortcuts. Code written to hide what it does could still get past it, and so could a program it can't read, such as a build tool. Claude Code still asks before it runs a command that isn't on the allow list, so read those prompts.
- **The guard only runs in a trusted folder.** Claude Code ignores a project's hooks until you accept its "trust this folder" question.
- **The guard doesn't check connectors.** If you have connected email or Slack to Claude Code, only the instructions in `CLAUDE.md` stop Claude from sharing a run there.
- **The guard doesn't protect the calculation code.** Claude can propose edits to `dso_agent/` other than `config.py`. The tests and your review cover those.
- **The ledger check compares totals only.** It can't tell whether the balance was really taken from the ledger, or find errors that cancel out. A difference is flagged but doesn't block approval.
- **The checks can't judge meaning.** A sentence can have the right number and still draw the wrong conclusion.

## Human review checkpoints

- [ ] Read the whole commentary, not only the summary
- [ ] Confirm that each recommended next step makes sense with the account owner
- [ ] Check the "Data gaps" section, and get any missing payment dates
- [ ] Enter the general ledger balance before the run, and explain any difference before approving
- [ ] Run `approve`, and record the audit log code outside the repo
- [ ] Run `status` just before sharing, and share only if it says APPROVED
- [ ] After any change to `config.py`, record the new `policy_hash` from `analysis.json`

## Data note

All data in this repo is synthetic. Before using real data, confirm that your company allows customer balances to be shared with Claude, keep real data out of any public repo, and confirm who owns each decision above.

## Review

Review this policy whenever the agent gains a new capability, connects to an external system, or is scheduled to run unattended.
