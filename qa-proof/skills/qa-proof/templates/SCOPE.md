# QA-proof test brief — <target>

One brief per run, beside the target's ledger (`docs/qa-proof/<target>/SCOPE.md`). The skill fills it from what the user
gave (text, files, links, tickets, PR, screenshots) and the code, asks only the gaps, and plays it back for a "go" before
S0. Every later stage reads its scope from here, not from chat.

## Config (read by `pick_tier.sh --scope`)

```qa-proof-scope
target <name>
# ledger <path>   omit to use the ledger of the settings module that holds the first path
# path <path-prefix/>   one line per area to cover; found by anchoring each requirement in the code
path src/example/export/
# exclude <path-prefix/> areas the user ruled out
# lenses that matter most for this run (subset of the settings file's lenses; empty = all)
focus privacy memory
# tier Light|Standard|Full only when the user overrides pick_tier.sh
tier
```

## 1. What to check
- **Target:** `<module / feature / screens / release version>`
- **Why now:** `<new feature, bug fix, refactor, release candidate, regression hunt>`
- **Base ref:** `<last release tag or commit>` · **Deadline / time budget:** `<date, hours>`
- **Sources given:** `<paths, links, ticket ids, PR, screenshots — each with what it contributed>`

## 2. Requirements
Each row is one behaviour a tester could pass or fail. `P0` = release blocker, `P1` = must work, `P2` = should work.
Anchor = the file or type that implements it (found by grep, not guessed). `?` in Anchor or Check = an open question.

| Id | Behaviour | Check (given / when / then, one line) | Source | Kind | Priority | Anchor |
|---|---|---|---|---|---|---|
| R-1 | | | | logic | P0 | |

Kind: `logic | ui | device | perf | privacy | a11y | compliance | money`.

## 3. Must-check areas and suspicions
Places the user wants looked at hard, bug reports to reproduce, recent crashes, "it felt slow when…".
- `<area or report>`: `<what was seen, steps if known>` → `<R-id or new B- row>`

## 4. Out of scope
- `<area>`: `<why — not changed, covered elsewhere, owned by another team>`

## 5. Conditions
Devices, OS versions, languages, orientations, network, account states (free / premium / expired) this run must cover.
Defaults come from the project intake; list only what differs.
- `<condition>`

## 6. Open questions
Asked once, in one message; the answer goes in the row it settles, then the question is deleted here.
- `<Q-letter>`: `<question>` — default `<recommended>`

## 7. Playback (confirmed before S0)
`<3–6 lines: what will be checked, how deep (tier), what will not, what people will still do by hand>`
Confirmed by `<who>` on `<date>`.

## Changes after confirmation
- `<date>`: `<what changed, who asked, stages to rerun>`
