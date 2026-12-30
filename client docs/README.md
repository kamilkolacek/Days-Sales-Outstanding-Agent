# Client docs

Six pieces for taking the DSO agent to a client, a CFO or a board. Each comes as a PDF to send; the memos and the guide also have a Markdown copy that reads on GitHub, and the two decks come as editable PowerPoint in Arial.

| # | Document | For | Files |
|---|---|---|---|
| 1 | Executive memo | A CFO: why DSO rose to 74.4 days at Oct 31, 2026, what drove it, the accounts to act on and the decisions needed | [Markdown](01-executive-memo.md) · [PDF](01-executive-memo.pdf) |
| 2 | Controls and risk memo | A controller, internal audit or an audit committee: control matrix, segregation of duties, data handling, AI risks, open gaps | [Markdown](02-controls-and-risk-memo.md) · [PDF](02-controls-and-risk-memo.pdf) |
| 3 | Board presentation, 9 slides | An audit committee: the trend, the October bridge, ageing, the accounts to act on, disputes and decisions | [PowerPoint](03-board-presentation.pptx) · [PDF](03-board-presentation.pdf) |
| 4 | DSO dashboard, 2 pages | A one-glance view: headline metrics, the trend, both bridges, ageing, the accounts to act on, disputes and what to confirm | [PDF](04-dso-dashboard.pdf) |
| 5 | Client pitch deck, 11 slides | A first meeting with a prospective client: problem, results, how it works, controls, a 4-week pilot and pass marks | [PowerPoint](05-client-pitch-deck.pptx) · [PDF](05-client-pitch-deck.pdf) |
| 6 | Overview and instructions | The team that runs it each month: inputs, commands, outputs, how to review and how the read reaches the CFO | [Markdown](06-overview-and-instructions.md) · [PDF](06-overview-and-instructions.pdf) |

Documents 1, 3 and 4 are written as if for the fictional Lumina Streaming Co., as of the Oct 31, 2026 month-end. Every figure in them comes from a fresh run of `python3 -m dso_agent analyze` on the sample data in [`data/`](../data/), which gives the same figures as the published run in [`examples/sample-run/`](../examples/sample-run/) (only the run ID and timestamp differ). A few figures are simple arithmetic on that output: the undisputed part of Summit Airlines' balance ($96,411), the cash held by one day of DSO (about $39,500, 90-day sales ÷ 90), the growth in receivables since May ($745,843) and the totals of open disputes. The credit-limit comparison for Horizon Sports Network and Polaris Fitness Studios comes from [`customer_master.csv`](../data/customer_master.csv); the agent itself does not test credit limits. The sample run's commentary has not been approved by a controller, and the documents say so.

The existing [dashboard picture](../docs/dashboard.png), [sample dashboard](../examples/sample-run/dashboard.html) and [commentary](../examples/sample-run/commentary.md) match the run and are left as they are.

## Data points worked around

- **Summit Airlines Inflight's dispute shows as two amounts.** In `analysis.json`, `past_due_in_dispute` is $114,411: the whole open balance of the invoice that carries a dispute. The repository's dashboard and commentary show the disputed amount from `disputes.csv`, $18,000. Both are right for what they measure. These documents show both, label which is which, and call the difference ($96,411) the undisputed part. Atlas Education Network has the same pattern: $28,534 on the disputed invoice against an $8,400 claim.
- **The undated $60,000 partial payment** on invoice INV-1018-202606 changes October's rise from 5.3 days to 3.8 days (and Horizon Sports Network's share from 3.61 to 2.10) if it arrived after Sep 30. The documents use the run's 5.3 and state the alternative each time October's change is the headline.
- **The bridges' "Other 15 customers" line** in the run excludes only the five named customers in each bridge. The executive memo's driver table names six customers across both bridges, so its "all other customers, and rounding" line is +0.32 for October and +1.39 since May; the totals are unchanged.

Targets and names in [brackets] in the controls memo and the pitch deck are placeholders to fill in per client.

Nothing here is accounting or credit advice. The company, its customers and account owners are made up, and no firm has reviewed or endorsed these documents.
