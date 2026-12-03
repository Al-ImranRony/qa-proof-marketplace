---
name: qa-proof
description: Run the QA-proof pipeline that takes an iOS app's module, feature or release version from code freeze to release-ready with the fewest tokens and hours, replacing a manual QA pass. Works for any iOS app type and setup (UIKit/SwiftUI, project/workspace, SPM/CocoaPods/XcodeGen/Tuist). Use when the user asks to QA, harden, release-check or "make release-ready" a module, feature, branch or version, to run a QA-proof stage (freeze, machine pass, matrix, gap tests, UI run, device run, risk review, fix loop, exit check), to pick a QA tier or estimate QA time/tokens, to run QA continuously between releases, or to write the PM QA report.
---

# QA-proof: freeze to release-ready

**Goal:** do the QA team's job by machine. Find and fix every issue the app's features are known to cause, prove the tests catch bugs, and leave people only a short sign-off of things a machine cannot judge, each with its reason. The machine tests; the model reads only failures; every bug needs a failing test; a ledger holds all state, so any session can pick it up.

## 0a. Platform check (first)

The build, test and simulator stages need **macOS with Xcode** (`xcodebuild`, `xcrun simctl`). On Windows or Linux:
- Do intake (0b), spec learning (1), the matrix (S2) and the static review lenses (S6, reading only) there.
- Tell the user that S0 freeze, S1, S3–S5, S7 and S8 need a Mac: their own, a remote Mac, or a macOS CI runner. Ask which, once, then stop before those stages. Do not try to build on Windows.

## 0b. Intake gate (required before any stage)

No stage runs until the spec intake is complete. Its questions are in `templates/INTAKE.md`.
1. Copy `templates/INTAKE.md` to `docs/qa-proof/INTAKE.md` in the target repo (or reuse it if it exists) and read what is already answered there, in the settings file, and in the repo (README, CLAUDE.md/AGENTS.md, spec files, PRD/acceptance docs, Figma links).
2. Ask **every still-missing required item in ONE message**, lettered, each with a recommended default. Items marked `optional` may be skipped.
3. Record each answer in `INTAKE.md` with who answered and the date. If the user says "use defaults", write each default into `INTAKE.md` marked `(default)`, so the run is auditable.
4. An item the repo answers is not asked again. A scanner-type app (VisionKit, AVCapture, PDFKit, OCR) also needs section D of `INTAKE.md`.

The intake gate is what makes the run efficient: the matrix (S2), the gap tests (S3) and the human checklist are only as good as these answers.

## 0c. Settings

Look for the project's settings file: `qa-proof.md` at the repo root, then `docs/qa-proof/PROJECT.md`.
- **Found:** read it. Its rules beat this skill's defaults.
- **Missing (first run in a project, one-time):**
  1. Run `scripts/ios_discover.sh --devices`. It finds Xcode, the workspace/project, package tooling, schemes, targets, test bundles, test plans, StoreKit configs, OS range, extensions, usage descriptions, background modes, entitlements, imports, and the **capability packs** the app uses.
  2. Copy `templates/PROJECT.md` to `docs/qa-proof/PROJECT.md` and fill it from that output and the repo (README, CLAUDE.md/AGENTS.md). Map modules to folders.
  3. Ask the user, in ONE message with lettered questions and a recommended default each, only what the repo can't tell: which physical device, what "done" means for subjective features, who signs off, anything a pack's "Learn" list needs that the code doesn't show.
  4. No test target? S3 creates one (needs the user's OK to edit the project). No UI test target? Same for S4.

Then read the target's ledger (path from the module line; new target → copy `templates/LEDGER.md`).

## 1. Learn the specs

Most apps have no spec documents, so specs come from three places, in this order:
1. **The code:** screens, view models, settings, persisted keys, strings, analytics events, server payloads. Sonnet subagent, returns a feature list.
2. **The capability packs** in `references/ios-capability-packs.md` for every pack discovery printed: their "Learn" items, risks, checks and human residue.
3. **The user:** only the gaps, one lettered message. Record answers in the settings file so they are never asked again.

The result feeds S2 (matrix rows) and S6 (lens briefs).

## 2. Pick the tier, get the estimate

Run `scripts/pick_tier.sh <base-ref> [module-path]`. Base ref = last release tag or the ledger's `release-ready at`. It prints, per changed module: tier, why, risk files touched, and an **estimate** of tokens per model and hours. Show the estimate to the user before starting a Standard or Full run.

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
- S6 Risk review: one sonnet subagent per lens (`references/review-lenses.md`) plus each pack's risks for that lens, on the risk files (Light: the diff). You verify each finding.
- Human checklist (settings bank + packs' human residue, touched areas only) goes to the person now.

**Wave B — coverage where risk is** (Standard/Full): S2 matrix from the specs and packs' checks, risky areas first; S3 gap tests (≤4 batches); S4 UI flows for new screens, monkey, accessibility audit.

**Wave C — S7 fix loop, batched:** failing test first (run red), fix a batch in one area, run the module suite once per batch.

**Wave D — S8 exit check:** two clean S1 runs, monkey minutes with 0 crashes, every matrix row covered or human, no open critical/major. Plant 10 bugs (one per risk area, scratch worktree, catch ≥9) only when the harness is new or changed since `harness validated at`.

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
