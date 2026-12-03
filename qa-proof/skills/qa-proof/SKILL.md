---
name: qa-proof
description: Run the QA-proof pipeline that takes an iOS app's module, feature or release version from code freeze to release-ready with the fewest tokens and hours, replacing a manual QA pass. Works for any iOS app type and setup (UIKit/SwiftUI, project/workspace, SPM/CocoaPods/XcodeGen/Tuist). Use when the user asks to QA, harden, release-check or "make release-ready" a module, feature, branch or version, to run a QA-proof stage (freeze, machine pass, matrix, gap tests, UI run, device run, risk review, fix loop, exit check), to pick a QA tier or estimate QA time/tokens, to collect or turn specs, tickets, PRs, release notes or a test area into a test brief for QA, to run QA continuously between releases, or to write the PM QA report.
---

# QA-proof: freeze to release-ready

**Goal:** do the QA team's job by machine. Find and fix every issue the app's features are known to cause, prove the tests catch bugs, and leave people only a short sign-off of things a machine cannot judge, each with its reason. The machine tests; the model reads only failures; every bug needs a failing test; a ledger holds all state, so any session can pick it up.

## 0a. Platform check (first)

The build, test and simulator stages need **macOS with Xcode** (`xcodebuild`, `xcrun simctl`). On Windows or Linux:
- Do the settings, the project intake and the test brief (0b–1), the matrix (S2) and the static review lenses (S6, reading only) there.
- Tell the user that S0 freeze, S1, S3–S5, S7 and S8 need a Mac: their own, a remote Mac, or a macOS CI runner. Ask which, once, then stop before those stages. Do not try to build on Windows.

Two gates come before any stage: the **project intake** (once per app: how to build, test and sign off) and the **test brief** (every run: exactly what to check). Both ask the user only what the repo can't tell, in one message each.

## 0b. Settings (once per app)

Look for the project's settings file: `qa-proof.md` at the repo root, then `docs/qa-proof/PROJECT.md`.
- **Found:** read it. Its rules beat this skill's defaults.
- **Missing (first run in a project):**
  1. Run `scripts/ios_discover.sh --devices`. It finds Xcode, the workspace/project, package tooling, schemes, targets, test bundles, test plans, StoreKit configs, OS range, extensions, usage descriptions, background modes, entitlements, imports, and the **capability packs** the app uses.
  2. Copy `templates/PROJECT.md` to `docs/qa-proof/PROJECT.md` and fill it from that output and the repo (README, CLAUDE.md/AGENTS.md). Map modules to folders.
  3. No test target? S3 creates one (needs the user's OK to edit the project). No UI test target? Same for S4.

## 0c. Project intake (once per app)

Questions: `templates/INTAKE.md`. Copy it to `docs/qa-proof/INTAKE.md` (or reuse it), fill every item the settings file and the repo already answer, then ask **every still-missing required item in ONE message**, lettered, each with a recommended default. Section D is built from the packs discovery printed: each pack's **Ask** line (or, without one, its **Learn** items), minus what the code shows. Record each answer with who and when; "use defaults" writes each default marked `(default)`. An answered item is never asked again; revisit only when the app changes (new pack, new target, new sign-off owner).

## 1. Test brief (every run, required before S0)

The brief says exactly which behaviours and code areas this run covers, so every later stage spends tokens only there. Template: `templates/SCOPE.md` → `docs/qa-proof/<target>/SCOPE.md`, beside the target's ledger (new target → also copy `templates/LEDGER.md`).

1. **Collect what the user gave, in any form.** Free text, spec/PRD/acceptance files, release notes, a PR (`gh pr view <n> --json title,body,files`), a ticket or doc link (read it through a connected tool; if the tool needs sign-in, ask the user to paste it), screenshots or Figma frames (read the images), a crash or bug report, or just "the export flow". Note each source in section 1. No input beyond a module name → the code and the packs are the spec (step 2 still runs).
2. **Turn it into requirements** (sonnet subagent, ≤40 lines back): one row per behaviour a tester could pass or fail, each with a one-line given/when/then check, its source, kind and priority. Add the touched packs' **Learn** and **Checks** items for the area, and, when the spec is thin, what the code itself promises (screens, settings, strings, analytics events, persisted keys). Never invent a behaviour without a source; a guess is an open question.
3. **Anchor each requirement in the code** (same subagent): grep for its screen, type, string or event and record the file in Anchor. The union of anchors becomes the `path` lines of the config block; this, not the module's whole folder, is what S6 reviews and S2 maps. No anchor found → open question ("is this built yet?").
4. **Reconcile with the change:** `git diff --name-only <base>` over the module. A changed source file no requirement anchors → either add the requirement it implies or ask about it ("`Foo.swift` changed but nothing in the brief covers it: in scope?"). This is where unplanned changes and silent regressions get caught.
5. **Ask once.** One message: the open questions (≤8, lettered, a recommended default each), then a **playback**: 3–6 lines of what will be checked (requirement count by priority), how deep (tier and estimate from `pick_tier.sh <base> --scope <SCOPE.md>`), what is out of scope, what people will still do by hand. A precise request (named behaviours, a PR, a bug to reproduce) may have no questions: show the playback only.
6. **Wait for a "go".** No S0 before it. Record who confirmed and when. A later scope change goes in "Changes after confirmation" with the stages it reruns.

How the brief steers the run: `pick_tier.sh --scope` sizes the tier on the brief's paths only; S2 starts from the R-rows (they are the matrix's first rows, P0 first); S3 writes P0/P1 gaps first; S6 reviewers get the brief's paths ∩ risk paths and its `focus` lenses first; S4/S5 flows follow the brief's conditions; the human checklist takes only items for the brief's areas; S8 passes only when every R-row is covered or human; the report answers each R-row pass/fail/human.

## 2. Pick the tier, get the estimate

Run `scripts/pick_tier.sh <base-ref> --scope docs/qa-proof/<target>/SCOPE.md` (or `<base-ref> [module-path]` before a brief exists). Base ref = last release tag or the ledger's `release-ready at`. It prints, per changed module: tier, why, risk files touched, and an **estimate** of tokens per model and hours. Show the estimate to the user before starting a Standard or Full run.

| Tier | When | Stages | Target (medium module, ~12k lines) |
|---|---|---|---|
| Light | fixes only: ≤300 changed lines, no new files | S0, S1 (touched suites), S6 on the diff, S5 smoke, S8 rules (no seeding) | ~½ day, ~150k tokens |
| Standard (default) | new feature in a module with a validated harness | Light + S2/S3 for the new behaviour + its S4/S5 flows | ~1 day, ~400k |
| Full | new module, >3,000 changed lines, or more than a small change where no harness is validated yet | all stages, in waves | ~1.5 days, ~800k |

A release version = one run per changed module, side by side, each at its own tier.

**Model routing** (subagent `model` parameter):

| Work | Model | Share of tokens |
|---|---|---|
| Tier and plan decisions, verifying findings, fixes, product-decision recommendations, the exit verdict | front-tier (the session model, e.g. Opus) | ~35% |
| Review lenses, spec extraction, matrix rows, gap tests, UI flow scripts | sonnet | ~55% |
| Long log/crash triage, screenshot sheet scans, ledger summaries | haiku | ~10% |

Never spend the front-tier model on wide reading; never let a cheaper model decide a finding is real or write a fix.

## 3. Run in waves, best bug-finders first

Stage details: `references/stages.md` (read only the current stage's section). Tests run through the settings file's commands, or the generic `scripts/ios_test.sh` (any workspace/project/scheme, simulator or device, sanitizers, coverage, quiet output).

**Wave A — at freeze, all in parallel**
- S0 Freeze: commit, tier, base ref, estimate into the ledger.
- S1 Machine pass and S5 Device run: in the background (`run_in_background`); machine time, not tokens. Don't poll.
- S6 Risk review: one sonnet subagent per lens (`references/review-lenses.md`) plus each pack's risks for that lens, on the brief's paths ∩ risk paths (Light: the diff inside the brief's paths); the brief's `focus` lenses first, its must-check areas named in every brief. You verify each finding.
- Human checklist (settings bank + packs' human residue, the brief's areas only) goes to the person now.

**Wave B — coverage where risk is** (Standard/Full): S2 matrix seeded with the brief's R-rows (P0 first), then packs' checks for the brief's areas; S3 gap tests (≤4 batches); S4 UI flows for new screens, monkey, accessibility audit.

**Wave C — S7 fix loop, batched:** failing test first (run red), fix a batch in one area, run the module suite once per batch.

**Wave D — S8 exit check:** two clean S1 runs, monkey minutes with 0 crashes, every matrix row (every R-row included) covered or human, no open critical/major. Plant 10 bugs (one per risk area, scratch worktree, catch ≥9) only when the harness is new or changed since `harness validated at`.

## 4. Rules (every stage)

1. One frozen commit; a fix reruns only the stages it touched.
2. Every command through the quiet runners (`ios_test.sh`, `quiet_run.sh` or the settings file's own): log on disk, failures and the count on screen. Never paste build logs.
3. State lives in the ledger and the matrix, not in chat history.
4. Subagents return ≤40 lines; detail goes to the ledger.
5. A finding counts only with a failing test or an exact reproduction.
6. Touched-area tests while fixing; the full module suite at S1 and S8.
7. Screenshots to disk; look only behind a failed check.
8. Device rules from the settings file are absolute (which device, unlocked only, never tap permission prompts, restarts are the user's call).
9. Shared references (goldens, snapshots) change only with the user's OK.
10. **Human residue only:** an item joins the human checklist only if it needs taste, a real person or place, a real account/payment/system UI, or hardware the run lacks. Write the reason beside it. Everything else gets a test.

## 5. Finish

- Ledger: tier, stage rows, bugs, human checklist status, `release-ready at <commit>` after S8, `harness validated at <commit>` if S8 planted bugs. Record actual hours and tokens next to the estimate so later estimates improve.
- Commit only the task's files when the user asks.
- PM report on request: `references/report.md`.

## Between releases (continuous mode)

On a merge or PR: S1 on the touched suites + the one S6 lens matching the touched risk paths, into the module's ledger. Freeze day then shrinks to Wave D and the human sign-off.
