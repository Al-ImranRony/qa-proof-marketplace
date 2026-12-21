# Review lenses (S6)

Give each reviewer subagent: the shared brief, ONE lens, and the file list. Model: sonnet. Run in parallel. The ADAPTER's `lenses` line says which lenses apply; add project-specific checks from the ADAPTER under the lens.

## Shared brief (paste into every reviewer)
You review code for one kind of defect only (the lens below). Read the listed files; follow calls into other files only when needed to prove a defect. Report only defects you can tie to a concrete input or sequence of events that produces a wrong result, crash, leak or rule break. No style, naming or "could be cleaner" notes. Return at most 8 findings, at most 40 lines total, most severe first, each as:
`<file>:<line> | <severity: critical|major|minor> | <defect in one sentence> | <trigger: the exact steps or input> | <test idea: how a test would fail today>`
If you find nothing provable, return `none`.

## privacy
Personal data shown, saved, logged or sent when it must not be: a face, text or plate left visible on a path that should hide it; a fallback that fails open (on error, shows the original); data kept after the user chose to discard it; data written to shared places (photo library, logs, analytics, pasteboard) without the user's action; settings toggled mid-operation that apply to only half of it.
Also: any timeout, curtain or "show anyway after N seconds" rule that reveals content the app is hiding while the thing that would make it safe (a gate, a detector pass, a face cover) has not arrived. Trigger: a slow or failed step, not only the happy path.

## memory
Peak and leak: full-size copies made where a smaller one would do; several full-size buffers alive at once; caches without a cap or not freed on memory warning; retain cycles in closures, observers, timers, delegates; work that continues after its screen is gone. Estimate peak bytes for the largest input on the ADAPTER's lowest device.

## concurrency
Data races and wrong-thread work: shared state written from two queues; UI touched off the main thread; results from an old request applied after a newer one; callbacks after teardown; locks held across async calls; work on the main thread that blocks it.
Also: completion handlers from system frameworks (PhotoKit, AVCapture, UNUserNotificationCenter, URLSession, share and picker delegates) run off the main thread unless documented otherwise; any screen state they read or write must hop to main first, and every hop must cover the reads, not only the writes. Two triggers that write the same record (auto-save and a manual save, two taps on Save) need an in-flight guard that the second one checks.

## state
Lifecycle and interruptions: background/foreground, lock, calls, permission changes mid-use, session errors and their recovery, double taps and re-entry, navigation during a running operation, counters and prompts that miss in-flight work, persisted settings that drift from the UI.
Also, four rules that catch the common escapes:
- **History after cancel:** for every editor with undo/redo, a cancel or discard must leave the undo and redo stacks as they were before the session, including when the user had already undone part of the session with the screen's own undo. Trace the sequence: act, undo, cancel; act, cancel, redo.
- **Shared device state:** anything set for a while on a shared resource (camera focus or exposure, torch, audio session category, frame rate, orientation lock, idle timer) must be restored on every exit path: done, cancel, error, background, interruption, and the next screen.
- **Deferred work has a drain everywhere:** a route, save or prompt held because its precondition is not yet true (a screen not ready, an editor on top) must be replayed at every point where that precondition can become true, not at one site. Count the enqueue sites and the drain sites; a held item with one drain that a common navigation path never reaches is a finding.
- **Re-entry:** a flow that can be started from two places (a button and a quick action, or a tab and a push) must apply the same guard in both (see `entry-parity`).

## money
Paid-feature gates: premium content reachable or exportable without the entitlement; a gate checked at the wrong moment (before an edit, not at export); restore/expiry not re-checked; analytics or paywall sources wrong.

## compliance
The ADAPTER's binding rules (store guidelines, permissions wording, tracking consent, data collection): a code path that breaks one. Cite the rule id.

## presentation
Every presented screen (sheet, full-screen cover, alert, popover, window or orientation change) has an unwind on every way it can end: its own button, a swipe down, the app going to background, a failed present, a presenter that was released. Check that each unwind also restores what the presentation changed (window or orientation refresh, the presenter's state, a hidden overlay). Check that every presenter of one shared screen goes through the same helper: grep the call sites of the screen's constructor or present call and list any that bypass it. A presentation with `isModalInPresentation` or a blocked dismiss needs an exit that cannot leave the user stuck.

## entry-parity
List every entry into the same screen or flow: buttons, tab shortcuts, quick actions, App Intents, push routes, universal links or URL schemes, home-screen widgets, Tools tiles, onboarding hand-offs. For each entry, read the handler and compare its guards and its state rules with the others: an existing screen re-opened, unsaved work kept or discarded, paywall and entitlement checks, the analytics source. A guard present in one entry and missing in another is a finding (trigger: the other entry, in the state the guard protects).

## layout-metrics
Layout values (insets, gaps, sizes, safe areas) applied on more than one path (cell dequeue, layout pass, a second screen, each display mode of a foldable or split view). Trigger: a display mode or orientation where the two paths disagree. Read the values at each call site and check they resolve to the same thing for every display mode the spec names. A constant pinned in a test is not evidence: the test must read the rendered frame of the view the call site produced.

## project-rules
The project's shipping rules (the settings file's `rules` file, typically CLAUDE.md "Hard Rules" and any compliance file). Quote the exact rule and the exact line that breaks it. Banned APIs and patterns come from the rules file, not from this lens's memory; the static checks in §Static checks list the common ones. A rule breach is a finding even when nothing crashes.

## i18n
Every user-visible string added or changed in the diff exists in every shipped language in the project's localisation files, and every key the code reads exists in the base language. Trigger: a user whose device language is one of the shipped ones sees English or the raw key. Report the key, the file that uses it, and the languages that lack it.

## Verifier (session model, not a subagent)
For each finding: open the cited lines; confirm the trigger really reaches them; write the failing test or exact reproduction. Keep it only if it fails today. Severity: critical = data exposure, crash on a common path, or money lost; major = crash or wrong result on a reachable path, or a device memory kill; minor = rare or cosmetic.

## Static checks (S1, no tokens)
Run these cheap greps over the module's changed files before the reviewers start. Each hit is a lead for a lens, not a finding. The settings file's `rules` file and `callback_api` lines extend the lists.
- **Banned APIs** (from the rules file; defaults shown): `UIImagePickerController`, `UIScreen.main` near `bounds` or `frame` (sizing), `CIFilter(` where the project mandates its image engine, `try!`, `as!`, force unwrap `)!` / `]!` in non-test code, `print(` in shipping code where the rules forbid logs.
- **Callback code:** lines that hand work to a system callback (`PHPhotoLibrary`, `performChanges`, `AVCaptureSession`, `UNUserNotificationCenter`, `URLSession`, `completionHandler`, `asyncAfter`, `addObserver`) in files outside the module's risk lines: list them as candidates for the concurrency and state lenses.
- **Deferred work:** every place that stores a pending value (`pending`, `held`, `queued`, `deferred` in a name) and the places that read and clear it. A store with no clear, or no read on a common path, is a lead for the state lens.
- **Timeouts that reveal:** `asyncAfter` or `Timer` whose closure sets `isHidden = false`, `alpha = 1`, shows a view or completes a gate. A lead for the privacy lens.
- **Shared state set and not restored:** `lockForConfiguration` or `setSession…`/`setCategory`/`torchMode` set without a matching reset in the same file or its stop path.
- **Strings:** new user-facing string literals or localisation keys in the diff, checked against every lproj or string catalogue (`git grep -c` per language). A key missing in any shipped language is a finding for the i18n lens.

## Caps (`subagent_caps on`)
N = ceil(1.5 × the 90th percentile of tool calls measured in benchmark runs). No number = no cap.

| Agent | Max tool calls |
|---|---|
| qa-lens-reviewer | 111 (12 S6 reviewers in baseline runs 1–2: p90 74 tool calls) |
| qa-spec-reader | (not measured: no spec-reader subagent in the baseline runs) |
| qa-log-triage | (not measured: no log-triage subagent in the baseline runs) |
