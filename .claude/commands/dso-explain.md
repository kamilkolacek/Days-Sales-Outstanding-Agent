---
description: Answer a question about the latest DSO run, or about one customer, in plain language
argument-hint: "[question or customer ID]"
---

Answer this question about the latest run: $ARGUMENTS

If it is empty, explain in one short paragraph why DSO moved since last month.

1. If no run exists, run `python3 -m dso_agent analyze`.
2. Find the figures with `python3 -m dso_agent facts <words>`, for example `facts C-1018`.
3. Answer in under 120 words. Copy every number exactly as `facts` prints it, and don't calculate new ones.
4. If the data can't answer the question, say so and name who could, such as the account owner.

This command only answers questions. It doesn't change any file.
