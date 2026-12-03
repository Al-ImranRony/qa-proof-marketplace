# QA-Proof

**A Claude Code skill that takes an iOS module, feature or release from code freeze to release-ready, doing most of a manual QA pass by machine.**

It works on any module, feature or release of any iOS app: a checkout flow, a PDF scanner, onboarding, a video exporter,
a whole version. You say *"QA the checkout module"*, *"check this PR against the spec"* or *"make 6.0 release-ready"*,
and give it whatever specs you have. QA-Proof turns them into a test brief you confirm, freezes a commit, runs your
tests under the sanitizers, writes the tests your specs need but your suite lacks, drives the app in the simulator and on a real phone,
sends focused reviewers through the risky files, fixes what it finds test-first, and then proves the tests work by
planting bugs and checking they get caught. What's left for people is a short checklist, with the reason each item
needs a human.

In the pilot, a camera module in a photo app, it found **23 issues in a module that already had 799 passing tests**, 9 of them major. Among them were 5
privacy holes, where a face could go uncovered, and 6 memory spikes of up to 789 MB on a 4 GB phone, which got the
app killed. All 23 are closed: fixed, decided by the product owner, or no longer reproducible.

## How it works

Four rules carry the whole design:

1. **The machine tests and the model reads only failures.** Every command logs to disk and prints the counts. The model
   never reads a build log.
2. **A finding counts only with a failing test or an exact reproduction.** Nothing gets reported as a "possible issue".
3. **State lives in two files, not in chat.** `MATRIX.csv` (every requirement → the test that covers it) and
   `LEDGER.md` (stages, bugs, human checklist). Any session can pick the run up.
4. **Prove the tests catch bugs.** Before a run is called done, ten bugs are planted in a scratch copy (one per risk
   area) and at least nine must be caught.

### Tell it what to check

Every run starts from a **test brief** (`docs/qa-proof/<target>/SCOPE.md`). Give it whatever you have: a few lines
("check the HEIF export after the colour fix"), spec or PRD files, release notes, a PR number, a ticket or doc link,
screenshots or Figma frames, a crash report, or just a module name. The skill then:

1. Turns it into numbered requirements (`R-1`, `R-2`…), each with a one-line pass/fail check, a source and a priority
   (P0 blocker, P1 must, P2 should).
2. Finds each requirement in the code. Those files, not the whole module, become the run's scope.
3. Compares that scope with the diff since the last release, and asks about any changed file nothing in the brief covers.
4. Asks you the open questions in one message (each with a recommended default), and plays the plan back: what it will
   check, how deep, what it won't, and what people will still do by hand.
5. Starts only after your "go". Every later stage reads its scope from the brief, and the exit check passes only when
   every requirement is covered by a test or on the human checklist.

### Stages

| | Stage | What happens |
|---|---|---|
| S0 | Freeze | Record the commit, tier and estimate in the ledger |
| S1 | Machine pass | Your suite plain ×3 (flakes), under Thread Sanitizer + Main Thread Checker and Address Sanitizer, plus line coverage per file |
| S2 | Test matrix | Every requirement from the specs, the code and the capability packs becomes a row: functional, boundary, negative, interruption, permission, premium, privacy, accessibility… mapped to an existing test or marked as a gap |
| S3 | Gap tests | Tests written for the gaps, test-first. A red test is a bug |
| S4 | Simulator UI run | Scripted flows, a seeded monkey run, accessibility audits, device sizes, dark mode, largest text, RTL, permissions denied, memory warnings |
| S5 | Device run | A real phone, driven by UI tests: flows the simulator can't do (camera, depth, Vision), a soak, interruptions, peak memory |
| S6 | Risk review | One reviewer per lens (privacy, memory, concurrency, state, money, compliance) on the risky files. Each finding is verified into a failing test or dropped |
| S7 | Fix loop | Failing test first, root cause, fix, then rerun only the stages the fix touched |
| S8 | Exit check | Two clean S1 runs, monkey minutes with 0 crashes, every matrix row covered or human, no open critical/major. Plant 10 bugs and catch at least 9 |

Stages run in **waves**, the best bug-finders first. Wave A runs at freeze, in parallel: S1 and S5 in the background,
the S6 reviewers, and the human checklist handed out. Then coverage where the risk is (S2–S4), then the fix loop, then
the exit check.

### Tiers: pay for the size of the change

`pick_tier.sh <last-release-tag>` reads the diff and prints a tier per changed module (or, with `--scope SCOPE.md`,
for the brief's files only), the risk files touched, and an
estimate of tokens and hours, before anything starts.

| Tier | When | Target (module of ~12k lines) |
|---|---|---|
| Light | Fixes only: ≤300 changed lines, no new files | ~½ day, ~150k tokens |
| Standard | A new feature in a module whose harness is already validated | ~1 day, ~400k tokens |
| Full | A new module, >3,000 changed lines, or no validated harness yet | ~1.5 days, ~800k tokens |

**Budgets and caps keep it inside the estimate on any app.** Each tier caps every test run (15 / 30 / 60 min), the
monkey run (5 / 15 / 30 min) and the device soak (none / 10 / 20 min), and scales the sanitizer passes. A run that hits
its cap stops, reports what finished, and splits the rest. Every stage gets a share of the estimate in the ledger; at
1.25× the skill pauses and offers the cheapest way on (narrow to P0, drop a lens, hand rows to people, or continue). A
Light run with a precise request writes its brief without a subagent (≤10k tokens).

These targets are estimates from the pilot, not yet measured across many runs. The skill records actual hours and
tokens next to the estimate in the ledger, so the figures sharpen with use.

**Model routing:** Sonnet does about 55% of the work (extraction, matrix rows, gap tests, review lenses), Haiku about
10% (log triage, screenshot sheets), and the session model about 35%. Only the session model decides whether a finding
is real or writes a fix.

**Between releases:** on every merge, run S1 on the touched suites plus the one review lens that matches the touched
risk paths. Freeze day then shrinks to the exit check and the human sign-off.

## Gets better with every run

Each project keeps its own memory in `docs/qa-proof/` (`LEARNINGS.md` plus three small tables), so the skill sharpens on
your app without anyone editing it:

- **Estimates calibrate.** Every run records its real tokens and hours. After three runs of a tier, `pick_tier.sh`
  scales that tier's estimate by your project's real median, so budgets and pause points fit your app.
- **Late finds become early checks.** A bug caught late, or by a person, adds a rule to the earliest stage or reviewer
  that could have caught it, and becomes a bug to plant in the next exit check.
- **Escaped bugs close the loop.** Tell it a bug slipped past a release-ready run: it writes the failing test, fixes it,
  adds the missing rule and re-proves the tests by planting that bug first.
- **Noise and questions shrink.** Findings that keep proving false become "don't report" rules; questions you always
  answer with the default stop being asked.
- **Spend follows yield.** A reviewer that finds nothing four runs running is suggested for demotion; cutting coverage
  always needs your OK.
- **Lessons for every app** are kept as proposals and sent to this repo as a pull request only when you ask.

## Works with any iOS app

On the first run in a project, `ios_discover.sh` finds Xcode, the workspace or project, the package tooling
(SPM, CocoaPods, XcodeGen, Tuist), schemes, test targets, StoreKit configs, entitlements, background modes and imports.
It then picks the **capability packs** the app needs out of 23: camera, photo editing, video, audio, teleprompter, purchases,
ads/tracking, notifications, health, widgets, data sync, location, on-device ML, auth, extensions… Each pack brings
what to learn, what tends to break, what to check and what stays human.

It writes this into `docs/qa-proof/PROJECT.md`, then asks you only what the code can't answer: which phone, what
"done" means for subjective features, and who signs off. It asks in one message, with a recommended default for each
question, and never asks again.

No UI test target? It offers to create one, and waits for your OK before it edits the project.

## Install

Needs Claude Code and Xcode on a Mac. The repo is public; no sign-in is needed to install it.

```bash
claude plugin marketplace add Al-ImranRony/qa-proof-marketplace
```

```bash
claude plugin install qa-proof@irony-skills
```

Start a new Claude Code session. Inside a session the same works as
`/plugin marketplace add Al-ImranRony/qa-proof-marketplace`, then `/plugin install qa-proof@irony-skills`.

**Update:**

```bash
claude plugin marketplace update irony-skills
```

```bash
claude plugin update qa-proof@irony-skills
```

**Without the plugin system:** clone the repo and run `./install.sh`. It links the skill into
`~/.claude/skills/qa-proof`; `./install.sh --copy` makes a standalone copy instead.

Then, in any iOS project:

> QA the checkout module for release

> QA-proof this PR against the spec in docs/specs/export.md: focus on HEIF and the paywall

> What tier does the change since v5.9.8 need, and what will it cost?

> Run the QA-proof exit check

> Write the PM QA report

## What's in the box

```
qa-proof/skills/qa-proof/
  SKILL.md                         the pipeline, rules, tiers, waves
  references/stages.md             each stage in detail (read one at a time)
  references/review-lenses.md      the six reviewer briefs + the verifier
  references/ios-capability-packs.md  23 packs: learn / ask / risks / checks / human
  references/report.md             the plain-language PM report
  scripts/ios_discover.sh          finds the project setup and packs
  scripts/ios_test.sh              any scheme, sim or device, sanitizers, coverage, quiet output
  scripts/pick_tier.sh             tier + estimate from a diff, or from a test brief's files
  scripts/quiet_run.sh             log to disk, counts on screen
  scripts/learn.sh                 run memory: calibration, reviewer yield, escaped bugs
  templates/PROJECT.md, INTAKE.md, SCOPE.md, LEDGER.md, LEARNINGS.md
```

## What it won't do

- **Replace taste.** How a look feels in daylight, a real phone call, a real purchase in the sandbox, hardware you don't
  own. These go on the human checklist with their reason. In the pilot that was 11 items, about 47 minutes.
- **Touch your phone's settings or permission prompts.** Device rules in `PROJECT.md` are absolute, and restarts are
  your call.
- **Change shared references on its own.** Golden images and snapshots are re-recorded only with your OK.
- **Commit without being asked.**

## License

MIT. Changes go through a pull request (see CONTRIBUTING.md).
