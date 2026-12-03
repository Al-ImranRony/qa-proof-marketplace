# Stages

Each stage: what it does, its inputs, how, what it writes, when it is done, its budget. `ADAPTER` = the project's settings file; `LEDGER` = the target's ledger; `BRIEF` = the run's test brief (`SCOPE.md` beside the LEDGER). Budgets are pilot estimates for a medium module (~80 files, ~12k lines); scale with size. The run's real budget per stage and the per-tier caps come from SKILL.md section 2 (budget guard); every test command carries the tier's `--max-minutes`.

## S0 Freeze (≈5k)
- **Do:** confirm the gates: the platform is macOS (0a), INTAKE.md has every required answer (0c), and the BRIEF is confirmed (section 7 names who and when). Missing → go back, never start without them. Record commit hash, branch, base ref, tier, date in LEDGER. Note any uncommitted work in the checkout that is not yours (never stash or reset it).
- **Done:** LEDGER has a stage table with S0 = done.

## S1 Machine pass (≈20k tokens, machine time per ADAPTER)
- **Do:** run ADAPTER `machine_pass` at the tier's passes (SKILL.md section 2): Light = touched suites once, failures rerun twice; Standard = the brief's suites twice with coverage plus Thread Sanitizer; Full = the module 3× with coverage, then Thread and Address Sanitizer. Each run capped; a `TIMEOUT` splits the remaining suites into the next batch.
- **Read:** the summary file only (failures, sanitizer reports, counts, files under the coverage floor).
- **Write:** a row per failure or report as a bug; flaky tests (pass on rerun) as `F-` rows.
- **Done:** 0 failures over 3 runs, 0 sanitizer reports, or each one is a ledger row.

## S2 Test-case matrix (≈60–200k, Sonnet)
- **Do:** start from the BRIEF's R-rows (same ids, P0 first), then add the behaviours the BRIEF's paths must have from the ADAPTER `specs` (spec docs, CLAUDE.md sections, compliance rules, analytics catalogue), the packs' checks, and the code's public surface. Nothing outside the BRIEF's paths. Light: R-rows only. Standard: R-rows + new behaviour. Full: R-rows, risky areas, then the rest of the BRIEF's paths.
- **Columns:** `id (R-n from the BRIEF, M-n added here), requirement, source, priority, kind (logic|ui|device|perf|privacy|a11y|compliance), covered_by (test name), layer (unit|ui|device|human), status (covered|weak|gap|human)`.
- **How:** map requirement → existing test by test *names* (grep), never by reading test bodies.
- **Done:** every row has a status; the gap list is in LEDGER.

## S3 Gap tests (≈100–250k)
- **Do:** write tests for `gap` and `weak` rows, P0 then P1 then risk rows first, at most four batches, through the ADAPTER test runner.
- **Write:** a test that fails = a bug row (`B-`), linked to its matrix id. A row that needs a decision = severity `decision`.
- **Done:** gap rows are covered, or marked human/device with a reason.

## S4 UI run (≈200k first time, ≈15k per later run)
- **Do:** scripted flows over the BRIEF's screens and conditions (devices, languages, account states), a seeded monkey (random taps) run for the tier's minutes, and the platform's accessibility audit. Reuse the existing harness; add flows only for new screens.
- **Read:** failures, crash/hang markers and counts only; screenshots as contact sheets, single screens only where a check failed.
- **Done:** flows green, monkey 0 crashes, audit issues filed.

## S5 Device run (≈100k, needs the ADAPTER device)
- **Do:** run ADAPTER device tests on the real device, under the BRIEF's conditions: privacy/leak checks, peak memory per mode, a soak for the tier's minutes, interruptions (lock, call, background, low power, storage full). Light: smoke (one shot per mode + peak memory).
- **Crash with no log:** pull the device's system crash logs into `docs/qa-proof/logs/` (local only: they can hold personal data) (`devicectl device copy from --domain-type systemCrashLogs` on iOS) before guessing; memory kills often leave only a jetsam report.
- **Done:** 0 leaks, peaks under the ADAPTER memory limit, soak with no crash/hang.

## S6 Risk review (≈100–400k; the most bugs per token)
- **Do:** one reviewer subagent per lens in `review-lenses.md` that the ADAPTER enables, `model: sonnet`, each given only its lens text, that lens's Active rules from `LEARNINGS.md` (checks to add, findings not to report), the BRIEF's must-check areas, and the file list (BRIEF paths ∩ risk paths, then the rest of the BRIEF paths; Light: the diff inside them). The BRIEF's `focus` lenses always run; others only if the ADAPTER enables them and a file in the list matches. Run them in parallel.
- **Verify:** for each finding, the session model checks it against the code and writes a failing test or exact reproduction. No proof → drop it. Proven → bug row.
- **Done:** every finding is a bug row or dropped with a one-line reason.

## S7 Fix loop (cost depends on bug count)
- **Do:** per bug: failing test, run red; fix. Group bugs in the same area; after a group, run the module suite once. Product-decision bugs: recommend the best-fit option, record the decision and who made it.
- **Guard:** never change shared references (goldens, snapshots) without the user's OK; pin the old path in a test when a new path takes over.
- **Done:** every bug is fixed, closed-not-a-bug, or deferred with the user's OK.

## S8 Exit check (≈30–80k)
- **Rules:** two clean S1 runs in a row; monkey/stress minutes per ADAPTER, 0 crashes; matrix rows covered or human, every BRIEF R-row included; every must-check area answered (a bug row or a test that shows it works); no open critical/major bug.
- **Planted bugs (only when the harness is new or changed):** in a scratch worktree, plant 10 realistic bugs, one per risk area, recorded escapes' patterns first (`escapes.tsv`); run S1 and S4; must catch ≥9. A miss = a new test, not a pass. Record `harness validated at <commit>`.
- **Done:** all rules met; LEDGER says `release-ready at <commit>`; the human checklist status is listed.
