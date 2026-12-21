# QA-proof settings — <project name>

The qa-proof skill reads this file first. Fill each part once; keep paths free of spaces in the config block.

## Config (read by `pick_tier.sh`)

```qa-proof
# module <name> <path-prefix/> <ledger path>
module example-module src/example/ docs/qa-proof/example-module/LEDGER.md
# risk <path-prefix/>  (privacy, memory, money and state code: reviewers start here)
risk src/example/capture/
# lenses from the skill's review-lenses.md that apply
lenses privacy memory concurrency state money compliance presentation entry-parity layout-metrics project-rules i18n
# shipping rules file the project-rules lens reads (SKILL.md 0b, INTAKE F4)
rules CLAUDE.md
# system-callback APIs the static checks look for, extra to the defaults (optional)
# callback_api PHPhotoLibrary performChanges
light_max_lines 300
full_min_lines 3000
# max_minutes <n>  raise every tier's test-run cap for slow suites (optional)
source_ext swift m mm h
# iOS (from ios_discover.sh; values may contain spaces)
ios_container MyApp.xcworkspace
ios_scheme MyApp
ios_sim <simulator udid>
ios_device <physical device udid>
ios_test_target MyAppTests
ios_uitest_target MyAppUITests
ios_testplan
ios_flags
packs core photo-editing purchases
# optional settings (SKILL.md 4b); a missing line = off
# meter on
infra_labels on
dedicated_sim on
# agents readonly
# subagent_caps on
# configs on
# config_parallel 3
# config <name> <model, - for spaces> [content_size=<v>] [lang=<l>] [region=<r>] [appearance=dark]; none = 5 defaults
# config xxxl iPhone-SE-(3rd-generation) content_size=accessibility-extra-extra-extra-large
# haiku_tasks s2-mapping,spec-extract
# learn on        extra lessons in this file at Finish (lessons.py); every run already learns in LEARNINGS.md
```

## Answers (questions already asked, never ask again)
- `<question>`: `<answer>` (who, date)

## Commands

Every command prints only failures and a count (wrap with the skill's `quiet_run.sh` if it does not).

| Job | Command |
|---|---|
| Build | `<build command>` |
| Module tests (named suites) | `<run selected tests>` |
| machine_pass (S1: 3× plain + coverage, race checker, memory checker) | `<command>` |
| UI tests / monkey (S4) | `<command; seed and minutes as env>` |
| Device tests (S5) | `<command; device id as env>` |
| Device crash logs | `<command>` |

Environment rules that every command needs: `<e.g. toolchain path, mandatory flags, simulator id>`.

## Specs (S2 sources)
- `<spec docs, CLAUDE.md sections, compliance rules, analytics catalogue>`

## Entry points and display modes (INTAKE B4, E6)
- Entries into each screen: `<screen → quick action / intent / push route / URL / tab shortcut / button>`.
- Display modes with their own layout: `<foldable open/closed, split view, orientations per device class>`.

## Devices
- Device for S5: `<name, id>`. Rules: `<unlocked only, never tap permission prompts, restarts are the user's call>`.
- Foldable or split-view checks that a simulator cannot do (fold state, real rotation under a sheet): `<device rows for S5>`.
- Memory limit per shot/screen on the lowest device: `<MB>`.

## Exit numbers (S8)
- Monkey/stress: `<30>` minutes, 0 crashes. Planted bugs: catch ≥9 of 10.

## Project-specific review checks (added under each lens)
- privacy: `<…>`
- money: `<premium gate rule, e.g. checked at export>`
- compliance: `<rules file>`

## Human checklist bank
Items only a person can judge, tagged by area so a run picks the touched ones.
1. [area] `<what to do, time>`

## Commit rules
- `<e.g. never stash/reset; commit only the task's files; message format>`
