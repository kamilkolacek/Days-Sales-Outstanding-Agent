# Human-in-the-Loop Policy: DSO Agent

## Purpose

This document says where a person must review or approve work in DSO Agent, and what the agent must never do on its own.

## Scope

The calculation engine (`dso_agent`) and the Claude Code workflow that writes the DSO commentary.

## Decision authority

| Decision | Agent alone? | Human required |
|---|---|---|
| Calculate DSO, the bridge, aging and the other metrics | Yes | None |
| Write the commentary | Yes, as a draft | Controller reviews and approves |
| Share the dashboard or commentary with a CFO or anyone else | No | Controller |
| Contact a customer or agree a payment plan | Recommendation only | Account owner |
| Settle a dispute or issue a credit | Recommendation only | Dispute owner and controller |
| Place a credit hold | No | Controller |
| Write off a balance | No | Controller / CFO |
| Change a definition, window or aging bucket (`config.py`) | No | Controller sign-off; the change shows in `policy_hash` |

## What the agent must never do autonomously

1. Type or calculate a number in the commentary.
2. Mark its own commentary as approved.
3. Send or share the commentary or the dashboard.
4. State why a customer paid late when the data doesn't show it.
5. Leave out an open dispute on a top account, or an undated payment.
6. Change the data, the results, the metric definitions or its own settings.

## How this is enforced

| Rule | Enforced by |
|---|---|
| No typed numbers | `validate` rejects digits and number words; Python fills in every figure |
| Numbers on the right customer | `validate` checks that each customer's figure follows that customer's name |
| Disputes and data gaps disclosed | `validate` rejects a draft that leaves them out |
| No approval by the agent | `validate` only accepts `status: DRAFT`; the page always says "Not yet approved" |
| No sending | There is no send code in the repo |
| Data and results are protected | Deny rules in `.claude/settings.json` |
| No invented causes, sound advice | **Not enforced by code.** Instructions in `CLAUDE.md`, and the controller's review |

## Known limitations

- **Approval is not recorded.** This version has no approve command. The controller approves outside the tool, for example by replying to an email or signing off in the close checklist.
- **The deny rules cover Claude's file-editing tools.** They don't inspect every shell command, so review the changes to a run before you rely on it. collections-agent has a stricter guard hook.
- **The checks can't judge meaning.** A sentence can have the right number and still draw the wrong conclusion.

## Human review checkpoints

- [ ] Read the whole commentary, not only the summary
- [ ] Confirm that each recommended next step makes sense with the account owner
- [ ] Check the "Data gaps" section, and get any missing payment dates
- [ ] Agree total AR to the general ledger before sharing
- [ ] After any change to `config.py`, record the new `policy_hash` from `analysis.json`

## Data note

All data in this repo is synthetic. Before using real data, confirm that your company allows customer balances to be shared with Claude, keep real data out of any public repo, and confirm who owns each decision above.

## Review

Review this policy whenever the agent gains a new capability, connects to an external system, or is scheduled to run unattended.
