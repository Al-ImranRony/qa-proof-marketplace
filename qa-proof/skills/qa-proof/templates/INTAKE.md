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

## C. Specs (required: one of these)
- C1. Spec documents, acceptance criteria or release notes (paths or links): `<...>`.
- C2. If none exist: the 5–10 core flows in plain words, one line each (for example "scan 3 pages, reorder, export PDF, share"): `<...>`.
- C3. Subjective features and who judges them (for example "scan quality: product owner"): `<...>`.

## D. Scanner and PDF features (required if the app scans, reads or writes PDFs)
- D1. Capture: VisionKit document camera, custom AVCapture, or photo import. Auto-capture and edge detection: `<yes/no, how>`.
- D2. Perspective correction and cropping: `<rules, corner handling>`.
- D3. Filters (colour, grey, black and white, enhance): `<list>`.
- D4. OCR: on or off, languages, and whether text is sent off the device: `<...>`.
- D5. Page handling: maximum pages per document, reorder, delete, rotate, add to an existing document: `<limits>`.
- D6. PDF output: page size, image compression, text layer, password protection, file naming, storage (local / iCloud / cloud sync), sharing and printing: `<...>`.
- D7. Import sources: Files, Photos, other apps: `<...>`.
- D8. Sample documents for scan tests (real paper or printed samples, and their location): `<...>`.

## E. Money, privacy and compliance (required)
- E1. Free and premium split, paywall trigger points, StoreKit product ids or the config file: `<...>`.
- E2. Permissions and their purpose strings (camera, photos, files, notifications): `<...>`.
- E3. Analytics and ads, and whether tracking needs ATT: `<...>`.
- E4. Privacy manifest, and the compliance rules the team must keep (for example `APPLE_COMPLIANCE_RULES.md`): `<path or "none">`.
- E5. Data that must never be logged, shown or sent (documents, names, OCR text): `<...>`.

## F. Test environment (required)
- F1. Test accounts and backend environment. Test values only; never real credentials: `<...>`.
- F2. Existing test targets: unit `<yes/no>`, UI `<yes/no>`. A new target needs the user's OK.
- F3. Physical device for the device run (model, id, reachable from this Mac): `<...>` (optional: "none, simulator only").

## G. Done and sign-off (required)
- G1. Who signs off the release, and who runs the human checklist: `<...>`.
- G2. Exit numbers: monkey minutes without a crash (default 30), planted bugs caught (default 9 of 10): `<...>`.
- G3. Known open bugs or accepted risks already decided: `<...>`.
- G4. Release date or deadline: `<...>`.

## Answers log
- `<question id>`: `<answer>` (who, date, or `(default)`)
