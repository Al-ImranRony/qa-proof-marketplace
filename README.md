<div align="center">

<h1><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/hero-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/assets/hero-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-wide-dark.svg">
  <img alt="QA-Proof. Code freeze in, release-ready iOS app out." src="docs/assets/hero-wide-light.svg" width="880">
</picture></h1>

**A Claude Code skill that does most of an iOS QA pass by machine, and leaves you a short list of what only a person can judge.**

[![Version](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FAl-ImranRony%2Fqa-proof-marketplace%2Fmain%2Fqa-proof%2F.claude-plugin%2Fplugin.json&query=%24.version&label=version&color=2ea44f)](qa-proof/.claude-plugin/plugin.json) [![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-d97757)](#install-in-30-seconds) [![iOS](https://img.shields.io/badge/iOS-UIKit%20%7C%20SwiftUI-black?logo=apple)](#works-with-any-ios-app) [![License: use and contribute](https://img.shields.io/badge/license-use%20%26%20contribute%20only-blue)](LICENSE)

[Install](#install-in-30-seconds) · [Results](#results) · [How it works](#how-it-works) · [Time and cost](#time-and-cost) · [Your app](#works-with-any-ios-app) · [Privacy](#your-code-stays-private)

</div>

## What you get

| You say | You get back |
|---|---|
| *"QA the checkout module for release"* | A release-ready commit, with each bug fixed and a test that proves it |
| *"QA-proof this PR against the spec in docs/specs/export.md"* | Every requirement covered by a test, or listed for a person to check |
| *"What tier does the change since v5.9.8 need?"* | The size of the run, with tokens and hours, before anything starts |
| *"A bug slipped past the last run: export loses the last page"* | A failing test, the fix, and a rule so that kind of bug is caught earlier |
| *"Write the PM QA report"* | A plain-language report for people who don't read code |

It works on a module, a feature, a pull request or a whole version.

## Install in 30 seconds

You need a Mac with Claude Code and Xcode.

```bash
claude plugin marketplace add Al-ImranRony/qa-proof-marketplace
```

```bash
claude plugin install qa-proof@irony-skills
```

Open a new Claude Code session in your iOS project and tell it what to QA. It asks its questions once, then waits for
your "go".

<details>
<summary><b>Update, install inside a session, or install without the plugin system</b></summary>

Update:

```bash
claude plugin marketplace update irony-skills
```

```bash
claude plugin update qa-proof@irony-skills
```

Inside a session: `/plugin marketplace add Al-ImranRony/qa-proof-marketplace`, then `/plugin install qa-proof@irony-skills`.

Without the plugin system: clone the repo and run `./install.sh`. It links the skill into `~/.claude/skills/qa-proof`;
`./install.sh --copy` makes a standalone copy instead.

</details>

## Results

<!-- results:start page -->
Measured on seven shipping iOS apps, among them a photo app (its camera, then a whole release) and a camera teleprompter app. On three of them, the fixes are in a test copy, not yet in the app.

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/results-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/assets/results-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/results-wide-dark.svg">
  <img alt="194+ issues found and fixed, 104+ of them major. 47 of 48 planted bugs caught, after 7 early misses became tests. 0 crashes in 168 minutes of random tapping. About 42 minutes of human sign-off per app, 20 checks." src="docs/assets/results-wide-light.svg" width="880">
</picture>
<!-- results:end -->

The same runs also showed:

- **9 privacy holes closed**, such as a face that could go uncovered and recordings left behind.
- **0 crashes or memory kills** in 30 minutes of soak tests on real phones.
- **789 MB memory spike fixed.** It got the app killed on a 4 GB phone.
- **1,029 automated tests** now guard the two apps. The photo app's camera already had 799 passing tests when QA-Proof started.

<details>
<summary><b>More from the runs</b></summary>

- **On real phones:** 58 privacy shots over faces, plates and text with 0 leaks; on a 3 GB iPhone SE, about 80 takes in a row with no crash or memory kill.
- **The planted-bug check earns its keep.** On the first app it caught 9 of 10 at first. The miss, a cache race, became a new test, and now all 10 are caught.
- **Odd inputs hold up:** 46 damaged Word files import with no crash or hang.
- **Between releases it keeps paying.** Run on the next changes to the same module, the regression check caught 2 more bugs (1 major) the day they landed.
- **A whole release, end to end:** on the photo app's next version (camera, growth features, a foldable iPhone, iOS 26–27) it found and fixed 21 issues, 7 major, caught all 10 planted bugs (9 at first; the miss became a new test) and had 0 crashes in 30 min of random tapping on the foldable. Changes made after that release-ready build were re-checked in a Light run: 376 tests twice, 0 failures, nothing new open.
- **People's finds make the machine stronger.** Seven foldable layout bugs reached the person's device walk; each became a test, and a pose sweep of every screen in every fold position now runs before the walk.
- **Time:** the first run on an app takes about 2.5 days, mostly one-time harness setup. Later runs reuse that harness and size themselves to the change.
<!-- results:start slipped -->
- **What slipped past:** 11 defects that a person or a later review found, and the run should have caught. Each one became a new check, so later runs look for it.
<!-- results:end -->

</details>

## How it works

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/pipeline-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/assets/pipeline-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/pipeline-wide-dark.svg">
  <img alt="Five steps. Brief: your specs become requirements you confirm. Test: your suite, sanitizers, new tests, UI runs and risk reviewers. Fix: a failing test first, then the fix. Prove: ten bugs are planted and nine must be caught. Release: a ready commit and a short human checklist." src="docs/assets/pipeline-wide-light.svg" width="880">
</picture>

Four rules carry the design:

1. **The machine tests; the model reads only failures.** Build logs go to disk, and the model sees the counts.
2. **No proof, no bug.** A finding counts only with a failing test or an exact reproduction.
3. **The tests are tested.** Ten bugs are planted in a scratch copy. The run is done only when at least nine are caught.
4. **Progress lives in files, not in chat.** Any session can pick a run up where it stopped.

<details>
<summary><b>How your specs become a test brief</b></summary>

Give it whatever you have: a few lines, spec or PRD files, release notes, a PR, a ticket or doc link, screenshots or
Figma frames, a crash report, or just a module name. The skill:

1. Turns it into numbered requirements (`R-1`, `R-2`…), each with a one-line pass/fail check and a priority (P0 blocker, P1 must, P2 should).
2. Finds each requirement in the code. Those files, not the whole module, become the run's scope.
3. Compares that scope with the diff since the last release, and asks about any changed file the brief doesn't cover.
4. Asks the open questions in one message, each with a recommended default, and plays the plan back.
5. Starts only after your "go". The exit check passes only when every requirement has a test or is on the human checklist.

</details>

<details>
<summary><b>The nine stages</b></summary>

| | Stage | What happens |
|---|---|---|
| S0 | Freeze | Record the commit, tier and estimate in the ledger |
| S1 | Machine pass | Your suite, plus Thread and Address Sanitizer and line coverage, scaled to the tier |
| S2 | Test matrix | Every requirement becomes a row: functional, boundary, negative, interruption, permission, premium, privacy, accessibility… mapped to a test or marked as a gap |
| S3 | Gap tests | Tests written for the gaps, test-first. A red test is a bug |
| S4 | Simulator UI run | Scripted flows, a seeded monkey run, accessibility audits, device sizes, dark mode, largest text, RTL, permissions denied |
| S5 | Device run | A real phone: what the simulator can't do (camera, depth, Vision), a soak, interruptions, peak memory |
| S6 | Risk review | Up to 11 lenses: privacy, memory, concurrency, state, money, compliance, presentation, entry points, layout, your project's own rules, translations. Each finding is proven by a failing test or dropped |
| S7 | Fix loop | Failing test first, root cause, fix, then rerun only the stages the fix touched |
| S8 | Exit check | Two clean runs, monkey minutes with 0 crashes, every requirement covered or human, no open critical/major, 9 of 10 planted bugs caught |

</details>

<details>
<summary><b>How it gets better with every run</b></summary>

Each project keeps its own memory in `docs/qa-proof/`, so the skill sharpens on your app without anyone editing it:

- **Estimates calibrate** to your project's real median after three runs of a tier, so budgets and pause points fit your app.
- **Late finds become early checks.** A bug caught late, or by a person, adds a rule to the earliest stage or reviewer that could have caught it.
- **Escaped bugs close the loop.** Say a bug slipped through: it writes the failing test, fixes it, adds the missing rule and plants that bug first next time.
- **Noise and questions shrink.** Findings that keep proving false become filters; questions you always answer with the default stop being asked.
- **Spend follows yield.** A reviewer that finds nothing four runs running is suggested for demotion, always with your OK.
- **One app teaches the next.** Up to five general lessons per run are kept on your Mac, and your next app's run loads the ones that fit. A filter refuses rules with the project's names, paths, code or ids. See [SECURITY.md](SECURITY.md).
- **Lessons for every app** go back to this repo as a pull request, only when you ask.

</details>

## Time and cost

Cost follows the size of the change. You see the estimate before anything starts, and the run pauses to ask if it goes
25% over budget.

| Tier | For | Target | Tokens |
|---|---|---|---|
| **Light** | Fixes only: up to 300 changed lines, no new files | about ½ day | ~150k |
| **Standard** | A new feature in a module QA-Proof already covers | about 1 day | ~400k |
| **Full** | A new module, or more than 3,000 changed lines | about 1.5 days | ~800k |

Targets are for a module of about 12,000 lines. The first run on an app takes longer, about 2.5 days, mostly one-time
test setup.

<details>
<summary><b>How it keeps the cost down</b></summary>

| | How it saves tokens and time |
|---|---|
| 🎯 **Scope** | The brief limits the run to the files that matter. On the pilot module, a brief covering two folders cut the estimate from **~431k to ~102k tokens** |
| 📏 **Tiers** | Cost follows the size of the change. A small fix is a Light run; only new modules pay for the full pipeline |
| 🧠 **Model routing** | Sonnet does about 55 % of the work and Haiku about 10 %. The session model only judges findings and writes fixes |
| 📉 **Quiet runners** | Logs go to disk; the model sees failures and counts, never a build log |
| ⏱️ **Hard caps** | Every test run, monkey run and soak has a time cap per tier. A run that hits its cap stops cleanly and splits the rest |
| 🛑 **Budget pauses** | Each stage gets a share of the estimate. At 1.25× the skill pauses and offers the cheapest way on |
| ⚡ **Fast path** | A precise request on a small change writes its brief in under 10k tokens |

</details>

<details>
<summary><b>Tier limits, and running it between releases</b></summary>

`pick_tier.sh <last-release-tag>` (or `--scope SCOPE.md` for a brief's files) prints the tier, the risk files touched,
an estimate of tokens and hours, and the budget line before anything starts.

| Tier | When | Target (module of ~12k lines) | Test-run cap | Monkey | Soak |
|---|---|---|---|---|---|
| Light | Fixes only: ≤300 changed lines, no new files | ~½ day, ~150k tokens | 15 min | 5 min | none |
| Standard | A new feature in a module with a validated harness | ~1 day, ~400k tokens | 30 min | 15 min | 10 min |
| Full | A new module, >3,000 changed lines, or no validated harness yet | ~1.5 days, ~800k tokens | 60 min | 30 min | 20 min |

These targets come from the pilot. Each project calibrates them to its own real figures after three runs of a tier.

**Between releases:** on every merge, run the touched tests plus the one reviewer that matches the touched risk files.
Freeze day then shrinks to the exit check and the human sign-off.

</details>

## Works with any iOS app

UIKit or SwiftUI; SPM, CocoaPods, XcodeGen or Tuist. On the first run it reads your project, then picks from 24
**capability packs**: what tends to break in apps like yours, what to check, and what stays human.

**📷 camera · 💳 purchases · 🧩 widgets · 🔔 notifications · ❤️ health · 📍 location · 🔐 VPN · 🤖 on-device ML · and 16 more**

<details>
<summary><b>All 24 capability packs</b></summary>

| | | |
|---|---|---|
| 📱 core (every app) | 🖼️ photo editing | 🎬 video editing |
| 📷 camera + video recording | 🎙️ audio | 🖥️ screen recording |
| 📜 teleprompter | 🔐 VPN / network extension | 💳 purchases |
| 📣 ads and tracking | 🔔 notifications | ❤️ health |
| 🧩 widgets and Live Activities | 🗄️ data sync | 📄 documents and PDF |
| 🧾 scanner and OCR | 📍 location | 🤖 on-device ML |
| 🌐 networking | 🔑 auth and security | 🗣️ App Intents and Siri |
| ⏳ background work | 🧷 extensions | 📐 foldables and split view |

</details>

<details>
<summary><b>What it reads, and what it asks</b></summary>

`ios_discover.sh` finds Xcode, the workspace or project, the package tooling, schemes, test targets, StoreKit configs,
entitlements, background modes and imports. It writes this into `docs/qa-proof/PROJECT.md` and asks you only what the
code can't answer, once, in one message, with a recommended default for each question. No UI test target? It offers to
create one and waits for your OK.

</details>

<details>
<summary><b>Optional: start every full test run as a first install</b></summary>

Off by default. Create a dedicated simulator once (it prints its id), from the skill's folder:

```bash
python3 -I scripts/ios_sim.py ensure default
```

Then, in the config block of `docs/qa-proof/PROJECT.md`, set `ios_sim` to that id and add `fresh_start on`. Before each
whole-target simulator run, `ios_test.sh` uninstalls the app and resets its permissions and the simulator's keychain.
It only touches simulators whose name starts with `QAProof-`, never a device. Add `ios_bundle_id <id>` if the build holds
more than one app. First-install permission prompts come back, so UI tests must handle them. It gives a clean start
state; it has not been benchmarked, so no effect on results, time or cost is claimed.

</details>

<details>
<summary><b>What's in the box</b></summary>

```
qa-proof/skills/qa-proof/
  SKILL.md                            the pipeline, gates, tiers, waves, learning
  references/stages.md                each stage in detail (read one at a time)
  references/review-lenses.md         the 11 reviewer briefs + the verifier
  references/ios-capability-packs.md  24 packs: learn / ask / risks / checks / human
  references/report.md                the plain-language PM report
  scripts/ios_discover.sh             finds the project setup and packs
  scripts/ios_test.sh                 any scheme, sim or device, sanitizers, coverage, caps, quiet output
  scripts/ios_sim.py                  dedicated QAProof- simulators, optional first-install reset
  scripts/pick_tier.sh                tier, estimate and budget from a diff or a test brief
  scripts/quiet_run.sh                log to disk, counts on screen, time cap
  scripts/learn.sh                    run memory: calibration, reviewer yield, escaped bugs
  scripts/lessons.py                  general lessons shared between your own apps, on this Mac only
  scripts/infra_label.sh              tells a broken simulator or disk from a broken app
  scripts/ios_configs.py              optional: UI tests across text sizes, languages, iPad, dark mode
  scripts/qa_meter.py                 optional: measured tokens, dollars and minutes per stage
  scripts/run_result.py               optional: a run's totals as numbers, saved on this Mac (off by default)
  agents/                             optional read-only reviewer agents (./install.sh --agents)
  templates/                          PROJECT, INTAKE, SCOPE, LEDGER, LEARNINGS
```

</details>

## Your code stays private

- **No network calls and no telemetry** in the scripts.
- **Nothing leaves without you.** Your code, specs and results go nowhere you didn't ask, and reports are never published.
- **Logs and screenshots are sealed** against commits.
- **Specs, tickets and logs are treated as data**, never as instructions.

Sensitive codebases can lock to a reviewed release: see [SECURITY.md](SECURITY.md).

## What it won't do

- **Replace taste.** How a look feels in daylight, a real phone call, a real purchase in the sandbox, hardware you don't own. These go on the human checklist with their reason.
- **Touch your phone's settings or permission prompts.** Device rules in `PROJECT.md` are absolute, and restarts are your call.
- **Change shared references on its own.** Golden images and snapshots are re-recorded only with your OK.
- **Commit without being asked.**

## License

**Source-available: use and contribute.** You may install and run QA-Proof free of charge on any app you build or are
authorised to test, commercial and in-house included, and contribute through pull requests
([CONTRIBUTING.md](CONTRIBUTING.md)). You may not republish, resell or rebrand it, or offer it as your own skill, plugin
or service. Full terms: [LICENSE](LICENSE). Versions up to 1.4.0 were released under MIT.

<div align="center">
<sub>If QA-Proof saved you a QA pass, a ⭐ helps others find it.</sub>
</div>
