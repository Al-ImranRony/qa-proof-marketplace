# Stages

Each stage: what it does, its inputs, how, what it writes, when it is done, its budget. `ADAPTER` = the project's settings file; `LEDGER` = the target's ledger; `BRIEF` = the run's test brief (`SCOPE.md` beside the LEDGER). Budgets are pilot estimates for a medium module (~80 files, ~12k lines); scale with size. The run's real budget per stage and the per-tier caps come from SKILL.md section 2 (budget guard); every test command carries the tier's `--max-minutes`.

## S0 Freeze (≈5k)
- **Do:** confirm the gates: the platform is macOS (0a), INTAKE.md has every required answer (0c), and the BRIEF is confirmed (section 7 names who and when). Missing → go back, never start without them. Record commit hash, branch, base ref, tier, date in LEDGER. Note any uncommitted work in the checkout that is not yours (never stash or reset it).
- **Dirty tree in scope:** `git status` must show no uncommitted change under a module's path. If it does, stop: either commit those changes into the freeze, or list them in LEDGER as excluded and say the run does not cover them. A release review that finds defects in uncommitted code means those defects escaped the freeze.
- **Done:** LEDGER has a stage table with S0 = done.

## S1 Machine pass (≈20k tokens, machine time per ADAPTER)
- **Do:** run ADAPTER `machine_pass` at the tier's passes (SKILL.md section 2): Light = touched suites once, failures rerun twice; Standard = the brief's suites twice with coverage plus Thread Sanitizer; Full = the module 3× with coverage, then Thread and Address Sanitizer. Each run capped; a `TIMEOUT` splits the remaining suites into the next batch.
- **Read:** the summary file only (failures, sanitizer reports, counts, files under the coverage floor).
- **Write:** a row per failure or report as a bug; flaky tests (pass on rerun) as `F-` rows.
- **Done:** 0 failures over 3 runs, 0 sanitizer reports, or each one is a ledger row.

## S2 Test-case matrix (≈60–200k, Sonnet)
- **Do:** start from the BRIEF's R-rows (same ids, P0 first), then add the behaviours the BRIEF's paths must have from the ADAPTER `specs` (spec docs, CLAUDE.md sections, compliance rules, analytics catalogue), the packs' checks, and the code's public surface. Nothing outside the BRIEF's paths. Light: R-rows only. Standard: R-rows + new behaviour. Full: R-rows, risky areas, then the rest of the BRIEF's paths. With `learn on`, apply the settings file's Lessons section first: each lesson is a row to add or a check to make.
- **Columns:** `id (R-n from the BRIEF, M-n added here), requirement, source, priority, kind (logic|ui|device|perf|privacy|a11y|compliance|i18n|layout|entry|lifecycle), covered_by (test name), layer (unit|ui|device|human), status (covered|weak|gap|human)`.
- **How:** map requirement → existing test by test *names* (grep) for `logic` rows. For `risk` rows (privacy, money, state, concurrency, layout, entry) the test **body is read** as well: a row is `covered` only if the test drives the call site that the requirement names. A test that pins a constant, or calls only a helper while the production path is different, is `weak`. (This is how a layout test that checked a metric, not the header the code dequeued, passed for a whole release.) With `haiku_tasks s2-mapping` (SKILL.md 4b) the name mapping runs on haiku; reading risk-row test bodies and writing the requirements stay sonnet.
- **Question the spec:** a rule that hides, disables or narrows a control the user can see (a compare/preview that does nothing in some modes, an option offered in one mode that belongs to another) gets kind `decision` and goes to the PM, not straight to `covered`. Tests that pin a design only prove the design, not that users want it.
- **Always-present rows** for every interactive screen, whatever the spec says: re-entry starts from the intended state (fresh vs restored, stated in the spec or asked); each control's enabled/disabled rule (off when it has nothing to act on); double tap and tap-during-animation on every tappable list, row, carousel and button; the module's option lists per mode match the mode.
- **Always-present rows** for every module, added in the release-review pass:
  - *History:* every editor with undo/redo: act → undo → cancel leaves redo empty; act → cancel → redo does nothing; apply after undo keeps the stack the spec says.
  - *Entries:* every entry into a screen (list them from the intake's E6 and the code's routes) applies the same guards and state rules; one row per guard, one entry per row where they differ.
  - *Shared device state:* every temporary setting on a shared resource (focus, exposure, torch, audio session, frame rate, orientation lock) has a restore row for each exit path.
  - *Reveal rules:* every timeout or deadline that shows content the app hides: a row for "the gate never arrives" and what the user sees then.
  - *Presentations:* every sheet or cover has a row per dismissal path (button, swipe, background, failed present), each checking the orientation or window state after.
  - *Layout:* each layout value used on more than one path has a row per display mode the spec names (phone, tablet, fold open and closed, split view, portrait and landscape).
  - *Strings:* one row per shipped language for each new user-visible string (i18n).
  - *Rules:* one row per hard rule in the rules file that can be broken by the change (a banned API, a forbidden pattern).
- **Transition rows (privacy):** a screen that hides content (faces, text, a cover) gets one row per transition it lives through (camera flip, mode switch, camera change, rotate): the content stays hidden on every frame of it, not only once the new picture is steady. Kind `privacy`, layer `unit` or `ui`.
- **Memory rows are not human by default:** a "check memory in Instruments" row is a UI test that writes marks (baseline, after N rounds, after 2N) while a Mac-side watcher reads `footprint`, `leaks` and `heap -s` on the simulator process at each mark. Read footprint, not only leaks and heap: some VM regions (e.g. Accelerate) are counted by neither. Only an on-device profile stays human.
- **Done:** every row has a status; the gap list is in LEDGER.

## S3 Gap tests (≈100–250k)
- **Do:** write tests for `gap` and `weak` rows, P0 then P1 then risk rows first, at most four batches, through the ADAPTER test runner.
- **Write:** a test that fails = a bug row (`B-`), linked to its matrix id. A row that needs a decision = severity `decision`.
- **Absence needs a positive control.** Any assertion that something is *not* there (no face, no text, no element, 0 events) first asserts, in the same test, that the detector finds it when it *is* there. A detector that returns 0 on error (`try?`, a nil result) must return a failure value instead; otherwise the check passes whatever the app does.
- **Synthetic events are not touches.** `sendActions`/direct handler calls prove the handler only. Interaction rows (double tap, tap mid-scroll or mid-animation, lift outside) also need a UI-layer test with real gestures (`doubleTap()`, `press`, coordinate taps during a glide).
- **Sequences, not single actions.** For every editor with history, generate the action sequences up to depth 3 over (act, undo, redo, cancel, apply) and assert the stacks after each. Hand-written single-step tests missed a cancel after an undo for a whole release.
- **Layout asserts the rendered frame.** A layout test reads the frame of the view the production call site created (the dequeued header, the cell, the real container) at each display mode, never a metric in isolation. A test that asserts only `rowGap == 0` proves the constant, not the screen.
- **Deterministic clocks and gates.** A timeout or curtain rule is tested with an injected clock and with the gate never arriving; the assertion is what is visible at the timeout, not that a timer was set.
- **Real device input formats.** Where the simulator stands in for hardware (a still played as the camera feed), tests also build inputs in the real device's formats: the depth/portrait matte as a grey-tagged one-channel buffer, frames carrying the camera's colour tag (BT.709), the device's pixel formats. A simulator feed without them hides crashes (a GPU filter asserting on a grey source) and colour shifts (a saved photo relabelled and darker).
- **Done:** gap rows are covered, or marked human/device with a reason.

## S4 UI run (≈200k first time, ≈15k per later run)
- **Do:** scripted flows over the BRIEF's screens and conditions (devices, languages, account states), a seeded monkey (random taps) run for the tier's minutes, and the platform's accessibility audit. Reuse the existing harness; add flows only for new screens.
- **Don't let the harness reset away bugs.** If launches wipe saved state (a "fresh" launch flag), at least one flow per screen opens, changes things, closes and reopens *without* the wipe, and checks the state the spec says re-entry should have.
- **Every interactive row gets a real double tap** and a tap while it is still moving; then check the pick, the position under its anchor, and that the row still scrolls.
- **Read:** failures, crash/hang markers and counts only; screenshots as contact sheets, single screens only where a check failed.
- **Device setups:** with `configs on`, `scripts/ios_configs.py` runs these flows under each setup (largest text, right-to-left, German, iPad, dark) with no tokens; write per-setup flows only for what it cannot express.
- **Display modes and rotation:** if the app supports a foldable, split view or both orientations on a device class, the flows for each orientation-sensitive screen run in each mode the intake lists (B4), and at least one flow rotates the device while a sheet is up and dismisses it by swipe and by its button, then checks the orientation of the screen underneath. Simulators can set orientation and window size; fold state is device-only and goes to S5.
- **Entries:** for every entry listed in INTAKE E6, one flow starts the screen from that entry in the state the guard protects (unsaved work present, paywall, an editor already on top), and checks the same outcome as the button path.
- **Done:** flows green, monkey 0 crashes, audit issues filed.

## S5 Device run (≈100k, needs the ADAPTER device)
- **Do:** run ADAPTER device tests on the real device, under the BRIEF's conditions: privacy/leak checks, peak memory per mode, a soak for the tier's minutes, interruptions (lock, call, background, low power, storage full). Light: smoke (one shot per mode + peak memory).
- **Crash with no log:** pull the device's system crash logs into `docs/qa-proof/logs/` (local only: they can hold personal data) (`devicectl device copy from --domain-type systemCrashLogs` on iOS) before guessing; memory kills often leave only a jetsam report.
- **New device tests:** a failure on their first run on a phone is rerun twice before it is a bug (cold start, permissions, device warm-up); passing on rerun = an `F-` row, a repeat = a bug row.
- **Done:** 0 leaks, peaks under the ADAPTER memory limit, soak with no crash/hang.

## S6 Risk review (≈100–400k; the most bugs per token)
- **Do:** one reviewer subagent per lens in `review-lenses.md` that the ADAPTER enables, `model: sonnet`, each given only its lens text, that lens's Active rules from `LEARNINGS.md` (checks to add, findings not to report), the BRIEF's must-check areas, and the file list (BRIEF paths ∩ risk paths, then the rest of the BRIEF paths; Light: the diff inside them). The BRIEF's `focus` lenses always run; others only if the ADAPTER enables them and a file in the list matches. Run them in parallel.
- **File list:** the list above, plus every file the S1 static checks flagged as callback code, deferred work or a timeout that reveals content, even outside the ADAPTER's `risk` lines. The release review's worst escapes were in share, export and push code that no risk line named. `pick_tier.sh` prints these candidates per module.
- **Entry and presentation review:** the `entry-parity`, `presentation` and `layout-metrics` lenses are read over the whole entry and presenter inventory, not only the changed files: a change to one presenter is checked against all of them.
- **Verify:** for each finding, the session model checks it against the code and writes a failing test or exact reproduction. The test must fail on the frozen commit, for the reason the finding gives (read the failure message: a crash in setup or a wrong selector proves nothing). No proof → drop it. Proven → bug row.
- **Done:** every finding is a bug row or dropped with a one-line reason.

## S7 Fix loop (cost depends on bug count)
- **Do:** per bug: failing test, run red; fix. Group bugs in the same area; after a group, run the module suite once. Product-decision bugs: recommend the best-fit option, record the decision and who made it.
- **Guard:** never change shared references (goldens, snapshots) without the user's OK; pin the old path in a test when a new path takes over.
- **Smallest fix:** change only what the root cause needs. No refactor, rename, clean-up, dependency change or new default in a fix commit. Anything a user, a saved file, the server or analytics would notice beyond the bug itself is a behaviour change: make it a `decision` row and get the user's OK before writing it.
- **Prove the fix:** the new test fails without the fix and passes with it, and both results are in the bug row. Then run the suites of every caller of a changed symbol (grep the callers) and, after the group, the module suite. Compare the failing tests with S1's list: a test that passed at S1 and fails now means the fix is wrong. Undo it or correct it; never edit that test to make it pass unless the user agrees the old expectation was wrong.
- **Second look:** before S8, one fresh sonnet reviewer gets only the fix diff (frozen commit → now) and one question: what behaves differently for a user, caller or saved data, apart from the listed bugs? The session model checks each answer; a real one is a bug row or a `decision` row.
- **Done:** every bug is fixed, closed-not-a-bug, or deferred with the user's OK.

## S8 Exit check (≈30–80k)
- **Rules:** two clean S1 runs in a row; monkey/stress minutes per ADAPTER, 0 crashes; matrix rows covered or human, every BRIEF R-row included; every must-check area answered (a bug row or a test that shows it works); no open critical/major bug; no human item open, including items carried from an earlier run or pilot (they count as open until someone walks them and the ledger says who and when).
- **Fixes after the clean runs:** a fix landed after the two clean S1 runs needs a fresh full run before `release-ready`, or the ledger states both commits: `release-ready at <commit>; last full run at <commit>; after it only <suites> ran`.
- **Planted bugs (only when the harness is new or changed):** in a scratch worktree, plant 10 realistic bugs, one per risk area, recorded escapes' patterns first (`escapes.tsv`); run S1 and S4; must catch ≥9. A miss = a new test, not a pass. Record `harness validated at <commit>`. Plant at least one of each: a privacy cover removed (catches a blind detector), saved state restored on re-entry, a second tap mid-animation that leaves a list off its anchor, a control left enabled with nothing to act on.
- **Plus one of each escape class in the ledger's Escapes table** (every defect a later review found that the run should have caught). Current classes: a presenter that skips the orientation refresh on one dismissal path; redo kept after a cancel that follows a tab undo; a camera focus lock never restored; a second entry point missing the first's guard; a timeout that reveals a hidden preview; a held route with one drain; a layout constant applied on the dequeue path only; a completion handler touching state off main; a banned API in a shipping file; a string missing in one language. Each planted bug must be caught by a lens, a static check or a matrix row, not only by a test someone wrote for it. If one is missed, the run adds the lens or row first.
- **Done:** all rules met; the ledger's Results table is filled (no bugs planted this run: `0 | 0 | 0`); LEDGER says `release-ready at <commit>`; the human checklist status is listed.
