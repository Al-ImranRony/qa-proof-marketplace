<div align="center">

# QA-Proof

**Code freeze to release-ready for any iOS app, with most of the manual QA pass done by machine.**

[![Version](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FAl-ImranRony%2Fqa-proof-marketplace%2Fmain%2Fqa-proof%2F.claude-plugin%2Fplugin.json&query=%24.version&label=version&color=2ea44f)](qa-proof/.claude-plugin/plugin.json)
[![Last commit](https://img.shields.io/github/last-commit/Al-ImranRony/qa-proof-marketplace?label=updated)](https://github.com/Al-ImranRony/qa-proof-marketplace/commits/main)
[![Stars](https://img.shields.io/github/stars/Al-ImranRony/qa-proof-marketplace?style=flat)](https://github.com/Al-ImranRony/qa-proof-marketplace/stargazers)
[![License: use and contribute](https://img.shields.io/badge/license-use%20%26%20contribute%20only-blue)](LICENSE)
<br>
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-d97757)](#install-in-30-seconds)
[![iOS](https://img.shields.io/badge/iOS-UIKit%20%7C%20SwiftUI-black?logo=apple)](#works-with-any-ios-app)
[![Capability packs](https://img.shields.io/badge/capability%20packs-23-8a63d2)](#works-with-any-ios-app)
[![Planted bugs caught](https://img.shields.io/badge/planted%20bugs%20caught-10%2F10-success)](#pilot-results)

[Install](#install-in-30-seconds) · [Results](#pilot-results) · [How it works](#how-it-works) · [Efficiency](#built-to-spend-little) · [Gets smarter](#gets-better-with-every-run) · [Packs](#works-with-any-ios-app) · [Security](#your-code-stays-private)

</div>

---

Tell Claude *"QA the checkout module"*, *"check this PR against the spec"* or *"make 6.0 release-ready"*. QA-Proof turns
whatever specs you have into a test brief you confirm, then tests, reviews and fixes the code by machine. You get back a
release-ready commit, every bug with the test that proves it, and a short checklist of the few things only a person can
judge.

It works on any module, feature or release of any iOS app: a checkout flow, a PDF scanner, a teleprompter, onboarding,
a video exporter, a whole version.

## Pilot results

Measured on a real, shipping module (the camera of a photo app) that already had **799 passing tests**.

<table>
<tr>
<td align="center"><h2>23</h2>issues found<br><sub>9 major · all 23 closed</sub></td>
<td align="center"><h2>10 / 10</h2>planted bugs caught<br><sub>proof the tests work</sub></td>
<td align="center"><h2>98.6 %</h2>of 512 test cases<br>run by machine<br><sub>7 left for people</sub></td>
<td align="center"><h2>~47 min</h2>of human sign-off<br><sub>11 checks, each with its reason</sub></td>
</tr>
<tr>
<td align="center"><h2>5</h2>privacy holes closed<br><sub>a face could go uncovered</sub></td>
<td align="center"><h2>789 MB</h2>worst memory spike fixed<br><sub>it got the app killed on a 4 GB phone</sub></td>
<td align="center"><h2>+116</h2>tests added<br><sub>799 → 915 · 82 % line coverage</sub></td>
<td align="center"><h2>0</h2>crashes in 30 min of<br>random tapping<br><sub>2,179 steps</sub></td>
</tr>
</table>

<details>
<summary><b>What else the pilot showed</b></summary>

- **On a real phone:** 58 privacy shots over faces, plates and text with 0 leaks, and a 20-minute soak with no crash, memory kill or hang.
- **The planted-bug check earns its keep.** It caught 9 of 10 at first. The miss, a cache race, became a new test, and now all 10 are caught.
- **Between releases it keeps paying.** Run on the next changes to the same module, the regression check caught 2 more bugs (1 major) the day they landed.
- **Time:** about 2.5 days, mostly one-time harness setup. Later runs reuse that harness and size themselves to the change.

</details>

### Second project: a camera teleprompter app

Run by another developer on his own app (camera, picture-in-picture, export, scripts, captions and teleprompter
settings), 3 December 2026.

<table>
<tr>
<td align="center"><h2>10 / 10</h2>planted bugs caught</td>
<td align="center"><h2>0</h2>crashes in 30 min of<br>random tapping</td>
<td align="center"><h2>0</h2>crashes or memory kills<br>in a 10-min recording soak<br><sub>~80 takes on an iPhone SE, 3 GB</sub></td>
<td align="center"><h2>~1.8M</h2>tokens for the whole run</td>
</tr>
<tr>
<td align="center"><h2>55 / 55</h2>automated tests pass<br>on a real phone</td>
<td align="center"><h2>114</h2>automated tests now<br><sub>90 unit and device · 24 UI</sub></td>
<td align="center"><h2>46</h2>damaged Word files imported<br>with no crash or hang</td>
<td align="center"><h2>~37 min</h2>of human checks left<br><sub>9 checks, each with its reason</sub></td>
</tr>
</table>

## Install in 30 seconds

Needs Claude Code and Xcode on a Mac. The repo is public, so no sign-in is needed.

```bash
claude plugin marketplace add Al-ImranRony/qa-proof-marketplace
```

```bash
claude plugin install qa-proof@irony-skills
```

Then start a new Claude Code session in your iOS project and say what you want:

> QA the checkout module for release

> QA-proof this PR against the spec in docs/specs/export.md: focus on HEIF and the paywall

> What tier does the change since v5.9.8 need, and what will it cost?

> A bug slipped past the last release-ready run: export loses the last page

> Write the PM QA report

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

## How it works

```mermaid
flowchart LR
    A["📝 Your specs<br/>text · PR · ticket · screenshots"] --> B["🎯 Test brief<br/>requirements you confirm"]
    B --> T["📏 Tier + estimate<br/>Light · Standard · Full"]
    T --> W1["⚡ Wave A<br/>tests + sanitizers<br/>risk reviewers<br/>device run"]
    W1 --> W2["🧩 Wave B<br/>test matrix<br/>gap tests<br/>UI + monkey"]
    W2 --> W3["🔧 Wave C<br/>fix loop<br/>failing test first"]
    W3 --> W4["✅ Wave D<br/>exit check<br/>plant 10 bugs"]
    W4 --> R["🚀 Release-ready<br/>+ short human checklist"]
    R -. "learns" .-> B
```

Four rules carry the whole design:

1. **The machine tests and the model reads only failures.** Every command logs to disk and prints the counts. The model never reads a build log.
2. **A finding counts only with a failing test or an exact reproduction.** Nothing gets reported as a "possible issue".
3. **State lives in files, not in chat.** The brief, the matrix and the ledger let any session pick the run up.
4. **Prove the tests catch bugs.** Before a run is called done, ten bugs are planted in a scratch copy and at least nine must be caught.

### Tell it what to check

Every run starts from a **test brief**. Give it whatever you have: a few lines, spec or PRD files, release notes, a PR,
a ticket or doc link, screenshots or Figma frames, a crash report, or just a module name. The skill:

1. Turns it into numbered requirements (`R-1`, `R-2`…), each with a one-line pass/fail check and a priority (P0 blocker, P1 must, P2 should).
2. Finds each requirement in the code. Those files, not the whole module, become the run's scope.
3. Compares that scope with the diff since the last release, and asks about any changed file the brief doesn't cover.
4. Asks the open questions in one message, each with a recommended default, and plays the plan back.
5. Starts only after your "go". The exit check passes only when every requirement has a test or is on the human checklist.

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
| S6 | Risk review | One reviewer per lens (privacy, memory, concurrency, state, money, compliance). Each finding is proven by a failing test or dropped |
| S7 | Fix loop | Failing test first, root cause, fix, then rerun only the stages the fix touched |
| S8 | Exit check | Two clean runs, monkey minutes with 0 crashes, every requirement covered or human, no open critical/major, 9 of 10 planted bugs caught |

</details>

## Built to spend little

| | How it saves tokens and time |
|---|---|
| 🎯 **Scope** | The brief limits the run to the files that matter. On the pilot module, a brief covering two folders cut the estimate from **~431k to ~102k tokens** |
| 📏 **Tiers** | Cost follows the size of the change. A small fix is a Light run; only new modules pay for the full pipeline |
| 🧠 **Model routing** | Sonnet does about 55 % of the work and Haiku about 10 %. The session model only judges findings and writes fixes |
| 📉 **Quiet runners** | Logs go to disk; the model sees failures and counts, never a build log |
| ⏱️ **Hard caps** | Every test run, monkey run and soak has a time cap per tier. A run that hits its cap stops cleanly and splits the rest |
| 🛑 **Budget pauses** | Each stage gets a share of the estimate. At 1.25× the skill pauses and offers the cheapest way on |
| ⚡ **Fast path** | A precise request on a small change writes its brief in under 10k tokens |

<details>
<summary><b>Tiers and their targets</b></summary>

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

## Gets better with every run

```mermaid
flowchart LR
    R["Run"] --> M["Record<br/>real tokens · hours<br/>bugs per reviewer"]
    M --> C["Calibrate estimates<br/>after 3 runs"]
    M --> L["Late or escaped bug<br/>→ earlier check<br/>→ planted next time"]
    M --> N["False findings → filters<br/>default answers → skipped"]
    C --> R
    L --> R
    N --> R
```

Each project keeps its own memory in `docs/qa-proof/`, so the skill sharpens on your app without anyone editing it:

- **Estimates calibrate** to your project's real median after three runs of a tier, so budgets and pause points fit your app.
- **Late finds become early checks.** A bug caught late, or by a person, adds a rule to the earliest stage or reviewer that could have caught it.
- **Escaped bugs close the loop.** Say a bug slipped through: it writes the failing test, fixes it, adds the missing rule and plants that bug first next time.
- **Noise and questions shrink.** Findings that keep proving false become filters; questions you always answer with the default stop being asked.
- **Spend follows yield.** A reviewer that finds nothing four runs running is suggested for demotion, always with your OK.
- **Lessons for every app** go back to this repo as a pull request, only when you ask.

## Works with any iOS app

On the first run, `ios_discover.sh` finds Xcode, the workspace or project, the package tooling (SPM, CocoaPods,
XcodeGen, Tuist), schemes, test targets, StoreKit configs, entitlements, background modes and imports. It then picks the
**capability packs** the app needs. Each pack brings what to learn, what to ask, what tends to break, what to check and
what stays human.

<details>
<summary><b>All 23 capability packs</b></summary>

| | | |
|---|---|---|
| 📱 core (every app) | 🖼️ photo editing | 🎬 video editing |
| 📷 camera + video recording | 🎙️ audio | 🖥️ screen recording |
| 📜 teleprompter | 🔐 VPN / network extension | 💳 purchases |
| 📣 ads and tracking | 🔔 notifications | ❤️ health |
| 🧩 widgets and Live Activities | 🗄️ data sync | 📄 documents and PDF |
| 🧾 scanner and OCR | 📍 location | 🤖 on-device ML |
| 🌐 networking | 🔑 auth and security | 🗣️ App Intents and Siri |
| ⏳ background work | 🧷 extensions | |

</details>

It writes this into `docs/qa-proof/PROJECT.md` and asks you only what the code can't answer, once, in one message,
with a recommended default for each question. No UI test target? It offers to create one and waits for your OK.

<details>
<summary><b>What's in the box</b></summary>

```
qa-proof/skills/qa-proof/
  SKILL.md                            the pipeline, gates, tiers, waves, learning
  references/stages.md                each stage in detail (read one at a time)
  references/review-lenses.md         the six reviewer briefs + the verifier
  references/ios-capability-packs.md  23 packs: learn / ask / risks / checks / human
  references/report.md                the plain-language PM report
  scripts/ios_discover.sh             finds the project setup and packs
  scripts/ios_test.sh                 any scheme, sim or device, sanitizers, coverage, caps, quiet output
  scripts/pick_tier.sh                tier, estimate and budget from a diff or a test brief
  scripts/quiet_run.sh                log to disk, counts on screen, time cap
  scripts/learn.sh                    run memory: calibration, reviewer yield, escaped bugs
  templates/                          PROJECT, INTAKE, SCOPE, LEDGER, LEARNINGS
```

</details>

## Your code stays private

Built for private and in-house apps. The scripts have **no network calls and no telemetry**; logs and screenshots are
sealed against commits; the skill never sends your code, specs or results anywhere you didn't ask, treats specs, tickets
and logs as data rather than instructions, and never publishes reports. Sensitive codebases can lock to a reviewed
release. Details and safe-install steps: [SECURITY.md](SECURITY.md).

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
