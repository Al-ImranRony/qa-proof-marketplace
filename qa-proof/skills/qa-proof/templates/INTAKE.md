# QA-proof intake — <app name>

Filled before any QA-proof stage runs. Answer each required item (or write `(default)` and the default you accept),
then add the answerer and date. Items the repo already answers only need a pointer to the file.

## A. Platform and access (required)
- A1. Mac for build and test: `<own Mac / remote Mac / macOS CI runner>`. Xcode version: `<e.g. 26.x>`. (Without a Mac, only intake, spec learning, S2 and the static S6 reviews run.)
- A2. Repo path or remote, and branch: `<path / url, branch>`.
- A3. Base ref for the change (last release tag or last release-ready commit): `<tag or commit>`.
- A4. Scope: `<one module / feature / whole app>`, and the release version and date: `<version, date>`.
- A5. Build and test commands the team uses, if known. Otherwise discovery finds them: `<command or "discover">`.

## B. App basics (required)
- B1. Bundle id, minimum iOS, supported devices (iPhone / iPad), orientations: `<...>`.
- B2. Languages, right-to-left support, dark mode: `<...>`.
- B3. Lowest-memory device the app must run on, and its RAM: `<model, GB>`.
- B4. Display modes the app supports: foldable (open and closed, inner and outer screens), split view or multitasking, portrait-only or both orientations per device class, and any mode that has its own layout. `<list, or "none">`. Each listed mode gets its own layout and rotation checks.

## C. Where specs live (required: one of these)
App-wide only. What a single run must check goes in that run's test brief (`templates/SCOPE.md`).
- C1. Spec documents, acceptance criteria or release notes (paths or links): `<...>`.
- C2. If none exist: the 5–10 core flows in plain words, one line each (for example "scan 3 pages, reorder, export PDF, share"): `<...>`.
- C3. Subjective features and who judges them (for example "scan quality: product owner"): `<...>`.

## D. Feature questions from the capability packs (required for each pack discovery printed)
Built at intake: for each pack, its **Ask** line in `references/ios-capability-packs.md` (or, without one, its **Learn**
items), minus what the code already shows. One lettered item each, with a recommended default.
- D1. `<pack>`: `<question>`: `<answer>`

## E. Money, privacy and compliance (required)
- E1. Free and premium split, paywall trigger points, StoreKit product ids or the config file: `<...>`.
- E2. Permissions and their purpose strings (camera, photos, files, notifications): `<...>`.
- E3. Analytics and ads, and whether tracking needs ATT: `<...>`.
- E4. Privacy manifest, and the compliance rules the team must keep (for example `APPLE_COMPLIANCE_RULES.md`): `<path or "none">`.
- E5. Data that must never be logged, shown or sent (documents, names, OCR text): `<...>`.
- E6. Entry points into each screen: buttons, tabs and tab shortcuts, quick actions, App Intents and Siri, push routes, universal links and URL schemes, widgets, onboarding hand-offs. For each screen, the entries that reach it. `<list, or "discover from the routes in the code">`. The entry-parity lens compares their guards.

## F. Test environment (required)
- F1. Test accounts and backend environment. Test values only; never real credentials: `<...>`.
- F2. Existing test targets: unit `<yes/no>`, UI `<yes/no>`. A new target needs the user's OK.
- F3. Physical device for the device run (model, id, reachable from this Mac): `<...>` (optional: "none, simulator only").
- F4. Shipping rules file the code must obey (for example CLAUDE.md "Hard Rules", a compliance file), and any banned APIs it names: `<path, or "none">`. The project-rules lens and the static checks read it.

## G. Done and sign-off (required)
- G1. Who signs off the release, and who runs the human checklist: `<...>`.
- G2. Exit numbers: monkey minutes without a crash (default 30), planted bugs caught (default 9 of 10): `<...>`.
- G3. Known open bugs or accepted risks already decided: `<...>`.
- G4. Release date or deadline: `<...>`.

## Answers log
- `<question id>`: `<answer>` (who, date, or `(default)`)
