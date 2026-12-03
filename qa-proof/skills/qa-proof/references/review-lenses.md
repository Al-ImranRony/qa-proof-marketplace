# Review lenses (S6)

Give each reviewer subagent: the shared brief, ONE lens, and the file list. Model: sonnet. Run in parallel. The ADAPTER's `lenses` line says which lenses apply; add project-specific checks from the ADAPTER under the lens.

## Shared brief (paste into every reviewer)
You review code for one kind of defect only (the lens below). Read the listed files; follow calls into other files only when needed to prove a defect. Report only defects you can tie to a concrete input or sequence of events that produces a wrong result, crash, leak or rule break. No style, naming or "could be cleaner" notes. Return at most 8 findings, at most 40 lines total, most severe first, each as:
`<file>:<line> | <severity: critical|major|minor> | <defect in one sentence> | <trigger: the exact steps or input> | <test idea: how a test would fail today>`
If you find nothing provable, return `none`.

## privacy
Personal data shown, saved, logged or sent when it must not be: a face, text or plate left visible on a path that should hide it; a fallback that fails open (on error, shows the original); data kept after the user chose to discard it; data written to shared places (photo library, logs, analytics, pasteboard) without the user's action; settings toggled mid-operation that apply to only half of it.

## memory
Peak and leak: full-size copies made where a smaller one would do; several full-size buffers alive at once; caches without a cap or not freed on memory warning; retain cycles in closures, observers, timers, delegates; work that continues after its screen is gone. Estimate peak bytes for the largest input on the ADAPTER's lowest device.

## concurrency
Data races and wrong-thread work: shared state written from two queues; UI touched off the main thread; results from an old request applied after a newer one; callbacks after teardown; locks held across async calls; work on the main thread that blocks it.

## state
Lifecycle and interruptions: background/foreground, lock, calls, permission changes mid-use, session errors and their recovery, double taps and re-entry, navigation during a running operation, counters and prompts that miss in-flight work, persisted settings that drift from the UI.

## money
Paid-feature gates: premium content reachable or exportable without the entitlement; a gate checked at the wrong moment (before an edit, not at export); restore/expiry not re-checked; analytics or paywall sources wrong.

## compliance
The ADAPTER's binding rules (store guidelines, permissions wording, tracking consent, data collection): a code path that breaks one. Cite the rule id.

## Verifier (session model, not a subagent)
For each finding: open the cited lines; confirm the trigger really reaches them; write the failing test or exact reproduction. Keep it only if it fails today. Severity: critical = data exposure, crash on a common path, or money lost; major = crash or wrong result on a reachable path, or a device memory kill; minor = rare or cosmetic.
