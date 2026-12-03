# PM report

Built from the ledger only. Plain words, no file names or code terms. As a document when the session has a document tool (a Claude Docs doc, otherwise a Markdown file in `docs/qa-proof/`). It is private to the user: never publish it, share it publicly or post it anywhere unless the user names the place. No secrets, customer data or real people's images in it.

Sections, in order:
1. **Lead (2–3 sentences):** passed or not, on what date; issues found, fixed, open; what is left for people and how long it takes.
2. **How we tested:** a drawing of the stages that ran (boxes left to right, rows of three), each box = name, two plain lines, and how many issues that stage found. One sentence under it on the fix loop and the planted-bug check.
3. **How we decided it was done:** table `Pass rule (set in the plan) | Bar | Result`, exit rules only; other accuracy figures (coverage %, leak count, test count) in one sentence under it.
4. **What we found:** issue totals by severity; table `Kind of issue | How many | Of them major | In easy words`; one line per product decision and who made it.
5. **What you asked us to check:** one row per brief requirement: `Requirement, in easy words | Priority | Result (works / fixed / open / for a person)`; then each must-check area with its answer, and what was left out of scope and why.
6. **Device numbers:** e.g. peak memory before → after per mode (table, or a chart when there are five or more values).
7. **Human checks:** which passed (with date and who), then a table of what should still be done: `# | What to do, in easy words | Why it matters | Time`.
8. **What is still left:** devices/settings not covered, minor notes not fixed, failures outside the target, one-time chores for developers.

Check every number against the ledger before publishing; recount severities from the bug rows rather than copying a summary line.
