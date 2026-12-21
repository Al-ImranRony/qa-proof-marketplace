# QA-proof ledger — <target>

Frozen at `<commit>` (<branch>), base `<ref>`, tier <Light|Standard|Full>, started <date>.
Harness validated at `<commit or "not yet">`.
Release-ready at `<commit or "not yet">`.
Brief: `SCOPE.md` (`<n>` requirements: P0 `<n>`, P1 `<n>`, P2 `<n>`), confirmed by `<who>` on `<date>`.

## Stage status
Estimate `<k tokens, h>` · pause at `<1.25× k>` · caps `<test-run min, monkey min, soak min>`.

| Stage | Status | Result | Budget (k) | Spent (k) | Minutes |
|---|---|---|---|---|---|
| Brief | | | | | |
| S0 | | | | | |

## Cost
(written by `scripts/qa_meter.py` when the settings say `meter on`)

| Stage | From | To | Wall min | Machine min | Opus fresh/write/read/out | Sonnet fresh/write/read/out | Haiku fresh/write/read/out | USD |
|---|---|---|---|---|---|---|---|---|

## Bugs
| Id | Found in | Severity | File | Symptom | Test | Status |
|---|---|---|---|---|---|---|

## Results
(numbers only, filled at S8; read by `scripts/run_result.py`)

| Planted | Caught first | Caught after new tests | Exit monkey min | Exit crashes |
|---|---|---|---|---|
| <n> | <n> | <n> | <n> | <n> |

## Escapes
Defects a human, a later review or a user found that this run should have caught (SKILL.md rule 13). Each needs a change before `release-ready at`.
| Id | Found by | Found in | Should have been caught by (stage / lens / row) | Change made (lens line, static check, matrix row, S3 rule) | Planted in S8? |
|---|---|---|---|---|---|

## Human checklist
Items carried from an earlier run or pilot are copied here as open; they pass only when walked.

| # | Item | Time | Status (who, date) |
|---|---|---|---|

## Minor findings (no test, not fixed)

## Notes
