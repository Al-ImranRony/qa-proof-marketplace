# iOS capability packs

`ios_discover.sh` prints `capability_packs`. Each pack below says what to learn (specs), what goes wrong (risks, fed to the S6 lenses), what a machine can check (by layer), and the human residue (what only a person can judge, with why). Use only the packs the app has. Read only their sections.

How to use a pack:
1. **Specs:** turn "Learn" into requirements from the code first (types, screens, settings, strings): app-wide ones at intake, area-specific ones into the run's test brief. Ask the user only what the code can't answer (the pack's **Ask** line when it has one), in one message, lettered, with a recommended default.
2. **Risks:** add the pack's risks to the named lens brief in S6.
3. **Checks:** each check becomes a matrix row with its layer (unit / ui / device).
4. **Human residue:** goes to the human checklist with its "why". Anything a machine could check never goes there.

---

## core (every app)
- **Learn:** screens and navigation map; onboarding and paywall order; permissions and when each is asked; supported devices (iPhone/iPad, orientations), OS range, languages, dark mode; offline behaviour; analytics events.
- **Risks:** state — cold/warm launch, background/foreground mid-task, low memory, interrupted onboarding; memory — leaks per screen, image/video peaks on the lowest device; concurrency — main-thread work (hangs), races on shared state, system completion handlers (PhotoKit, AVCapture, notifications, share delegates) touching screen state off main; compliance — permission asked before context, purpose strings vague, tracking before consent; entries — the same screen reached from a button, a quick action, an App Intent, a push route or a URL applies different guards; deferred work — a route or save held until a screen is ready, with one place that replays it; presentation — a sheet whose every dismissal path (button, swipe, background, failed present) must unwind the orientation or window state it changed; i18n — new strings missing in a shipped language, English or raw keys shown; rules — banned APIs and patterns named in the project's rules file.
- **Checks:** unit — view models, formatters, persistence round-trips, every entry's guard decision as a pure function; ui — every screen reachable, every entry (INTAKE E6) reaches it, a monkey run, `performAccessibilityAudit`, Dynamic Type XXL, dark mode, RTL language, iPad split view and rotation, a sheet dismissed by swipe and by its button; device — launch time, memory per screen, hangs (os_signpost / MetricKit), a soak; static — the banned-API greps, string-key parity across lproj files.
- **Human:** visual polish and copy tone (taste); first-run feel on a real phone (5 min).

## photo-editing (Core Image, Metal, Photos)
- **Learn:** every tool and its output; export formats, sizes, quality, HDR/colour space; premium tools; undo depth; drafts.
- **Risks:** memory — full-size copies, several buffers alive, 48 MP / panorama input; correctness — orientation, colour space (P3, HDR), alpha, EXIF/location kept or stripped as promised; state — undo after export, draft restore, undo/redo/cancel sequences (a cancel after the screen's own undo must leave redo as it was before the session); money — premium output exportable for free; concurrency — Photos completion handlers reading or writing editor state off main; duplicates — auto-save and a manual save writing one shot twice.
- **Checks:** unit — golden images per filter at ≤1/255, orientation matrix (8 EXIF orientations), export byte checks, undo/redo/cancel sequence generator (depth 3); device — peak memory on the largest photo; ui — every tool applies and undoes, apply/cancel after undo.
- **Human:** look quality of new filters (taste, 3 min).

## video-editing (AVFoundation composition/export) — also Reels and Story makers
- **Learn:** timeline rules (clip count, length limits), transitions, text/sticker layers, music, export presets (resolution, fps, HDR, aspect ratios 9:16, 1:1), templates and their downloads.
- **Risks:** memory/heat — export of 4K/60 or long clips, thermal throttling; correctness — audio/video sync drift, frame-accurate trims, rotation of portrait clips, variable frame rate input, HDR to SDR; state — export cancelled, app backgrounded mid-export, phone call during preview, storage full; licensing — bundled music used outside its licence.
- **Checks:** unit — composition builder outputs (durations, time ranges), template JSON decode; device — export each preset and read back duration/fps/size/sync (AVAsset checks), background during export, low storage; ui — timeline edits, undo.
- **Human:** feel of scrubbing and transitions on device (5 min); a real share to Instagram/TikTok (third-party app, 3 min).

## camera (AVCaptureSession)
- **Learn:** modes, lenses, flash, zoom, formats, what is saved (original, depth, live photo); for video: resolution, fps, codec (HEVC/H.264), HDR, audio source, maximum take length, where takes are saved.
- **Risks:** state — interruptions (call, Siri, another camera app), session runtime errors, permission revoked; shared device state — a tap's focus or exposure, torch or frame rate set for one moment must return to continuous on every exit (flip, stop, background, next screen); memory — capture pipeline peaks; privacy — anything recorded or saved without the shutter, a preview shown before its face or text cover is ready (a timeout that reveals it is a finding), a camera flip that shows the new person under the old cover; entries — a quick action that dismisses the open camera without the close path wipes unsaved shots; heat; duplicates — a save path that can run twice on one shot. Video: a take cut by an interruption, the app going to the background or storage running out must still end as a playable file; audio drifting from video in long takes; front-camera mirroring saved differently from the preview; recording orientation.
- **Checks:** unit — mode/settings models, a pure decision for each shared-state restore, the reveal rule with an unarmed gate and a stuck clock; device — capture per mode, peak memory, soak with thermal reading, interruption recovery, Reset Media Services, focus after a tap then a scene change. Video: a 10-minute take read back with AVAsset (duration, fps, A/V offset), a take interrupted by background and by a call ends playable, near-full storage stops cleanly with a message.
- **Human:** a real phone call mid-preview, real people in real light (8 min).

## audio (AVAudioEngine, players, equalizers, ringtone makers)
- **Learn:** effects/EQ bands and ranges, presets, background playback, file import/export formats (m4r for ringtones, length ≤40 s), Music library access.
- **Risks:** state — audio session interruptions (call, Siri, alarms), route changes (headphones out must pause), Bluetooth/AirPlay, background/lock screen controls, other apps' audio mixing; correctness — clipping at max gain, sample-rate mismatch, export length/format; concurrency — render-thread allocations or locks (glitches).
- **Checks:** unit — EQ math, preset save/load, export metadata (format, duration, sample rate); device — interruption and route-change notifications replayed, background play 10 min, Now Playing info; ui — controls reachable.
- **Human:** listening test of EQ presets on headphones (taste, 5 min); GarageBand/Settings ringtone install path (system UI, 3 min).

## screen-recording (ReplayKit, broadcast extension)
- **Learn:** in-app vs system-wide broadcast, mic/front-camera overlay, output quality, editing after recording, where files go (app group).
- **Risks:** memory — the broadcast upload extension's hard limit (~50 MB): any image buffer copy crashes it; state — recording stopped by system (call, lock, low storage), extension ↔ app hand-off through the app group, file finalisation when killed; privacy — protected content and keyboard capture handling; concurrency — sample buffer handler thread.
- **Checks:** unit — app-group file hand-off, finaliser; device — extension peak memory with Instruments/MetricKit during a 10-min broadcast, stop by lock/call, low storage; ui — start/stop flow via the in-app picker where possible.
- **Human:** starting a system broadcast from Control Center (system UI, 3 min).

## vpn-network (NetworkExtension)
- **Learn:** protocols (IKEv2, WireGuard, custom), servers list source, on-demand rules, kill switch, split tunnelling, account/subscription coupling.
- **Risks:** state — connect/disconnect/reconnect across Wi-Fi ↔ cellular, sleep, airplane mode, server down, config removed in Settings; privacy — DNS or IP leaks while connecting or when the tunnel drops, logging of traffic or IPs, credentials in UserDefaults instead of Keychain; memory — packet tunnel provider limit (~15–50 MB); money — VPN usable after the subscription ends; compliance — VPN app rules (organisation account, NEVPNManager purpose, privacy policy).
- **Checks:** unit — config builders, server list parsing, on-demand rules, Keychain storage; device — tunnel up/down states, reconnect after network switch, provider memory, DNS leak probe (resolve through the tunnel only), kill switch blocks traffic.
- **Human:** a real network move (walk off Wi-Fi) and a country/server speed sanity check (10 min).

## purchases (StoreKit, RevenueCat and others)
- **Learn:** products, trials, offers, paywall placements and sources, what each tier unlocks, restore, family sharing, refunds.
- **Risks:** money — premium reachable without entitlement, entitlement lost after relaunch/offline, expiry/refund/grace period not re-checked, double unlock; state — purchase interrupted, pending (Ask to Buy), paywall dismissed mid-purchase; compliance — price/terms shown, restore button, trial wording.
- **Checks:** unit — entitlement logic with `SKTestSession` (buy, expire, refund, revoke, grace, Ask to Buy), every gate's decision function; ui — each paywall placement opens and closes, restore flow.
- **Human:** one sandbox purchase and restore on a real device with a sandbox account (Apple account login; 10 min).

## ads-tracking (AdMob, ATT, attribution)
- **Learn:** ad formats and placements, frequency caps, premium removes ads, ATT prompt timing, SDKs and their data.
- **Risks:** state — ad shown over a paywall or mid-task, app-open ad racing the splash; compliance — ATT before tracking SDK starts, privacy manifest entries, children's data; memory — ad views leaking.
- **Checks:** unit — placement/cap logic, premium-no-ads; ui — no ad covers system prompts; static — privacy manifest vs SDKs.
- **Human:** none beyond core (ads are test ads in QA builds).

## notifications (UserNotifications, push)
- **Learn:** local schedules, push types, deep link routes, permission timing, quiet hours.
- **Risks:** state — schedules across time zones, DST, device restart, permission denied later; cold-launch deep link before UI exists; duplicates.
- **Checks:** unit — schedule builder across time zones/DST (inject clock and calendar), route parser; ui/sim — `xcrun simctl push` payloads cold and warm.
- **Human:** a real push on a real device after a day idle (overnight, 2 min).

## health (HealthKit) — fasting, fitness, sleep
- **Learn:** types read/written, units, what is computed (fasting windows, streaks), reminders.
- **Risks:** correctness — time zone travel and DST inside a fast, midnight crossing, units/locales; privacy — health data in analytics or logs; state — permission partially granted, data deleted in Health.
- **Checks:** unit — fasting/streak math with an injected clock over DST and zone changes; HealthKit writes via a mock store; device — authorisation sheet path (no tapping prompts automatically).
- **Human:** a real fast over a day boundary (passive, check next day, 2 min).

## widgets-live (WidgetKit, Live Activities)
- **Learn:** widget families, timelines, refresh budget, Live Activity start/update/end.
- **Risks:** data out of date, app group sync, timeline crash on empty data, budget exhaustion.
- **Checks:** unit — timeline provider with empty/full/stale data; snapshot tests per family; sim — Live Activity lifecycle.
- **Human:** home-screen look in light/dark/tinted (taste, 2 min).

## data-sync (Core Data, SwiftData, CloudKit, Realm)
- **Learn:** model versions, migrations, sync rules, conflict policy, backup/export.
- **Risks:** migration from every shipped model version, data loss on failed load, conflicts across devices, main-thread fetches, store growth.
- **Checks:** unit — migrate fixtures of each shipped version, round-trip, conflict merge; device — large-store performance.
- **Human:** two-device sync with a real iCloud account (Apple login; 5 min).

## documents-pdf (invoices, receipts, reports)
- **Learn:** templates, fields, tax/discount/currency rules, numbering, PDF/print/share, clients and items storage.
- **Risks:** correctness — rounding, currency and locale formats, tax combinations, long text overflow, multi-page breaks, invoice number collisions; data loss; privacy — client data in logs/analytics.
- **Checks:** unit — totals math table-driven (taxes, discounts, rounding modes, currencies), number sequence; snapshot of rendered PDF pages per template and locale; ui — create → preview → share.
- **Human:** print on a real printer (hardware, optional 3 min).

## scanner-pdf (document scanning, OCR, PDF pages)
- **Learn:** capture source (VisionKit document camera or AVCapture), edge detection and auto-capture, perspective correction and crop, filters, OCR and its languages, page limits, reorder/delete/rotate, PDF export (page size, compression, text layer, password), file storage and naming, import from Files/Photos, share and print.
- **Ask:** capture source (VisionKit / custom AVCapture / photo import) and auto-capture; perspective and crop rules; filter list; OCR on or off, its languages, and whether text leaves the device; page limits and reorder/delete/rotate/append; PDF page size, compression, text layer, password, naming, storage (local / iCloud / cloud) and print; import sources; where sample documents for scan tests are.
- **Risks:** memory — a 50–100 page batch of full-resolution images on the lowest device, peak during PDF export; data loss — pages lost when the app is killed mid-scan or mid-export, a half-written PDF replacing a good one; correctness — skewed or mirrored pages after perspective correction, rotation from EXIF, page count in the PDF not matching the scan count, OCR text in the wrong order; privacy — scanned documents or OCR text in logs, analytics, thumbnails cached outside the sandbox, or uploaded when the user expects on-device; state — scan interrupted by a call or the camera being taken by another app, deleting a page while exporting.
- **Checks:** unit — perspective and crop math on fixture images (corner inputs, rotations), page-count round trip (scan N → PDF has N pages), file naming collisions; golden — rendered pages from the fixtures within tolerance; static — no document content in logging calls; ui — scan → reorder → export → share, delete during export refused or queued; device — peak memory exporting the largest batch the intake allows, a 20-minute soak of scan and export.
- **Human:** real paper scans on the real phone in normal and poor light, at angles and with a finger over the page (the camera's behaviour is not a fixture); scan quality judged against the product owner's samples (taste); printed output on a real printer if printing is in scope (hardware, 3 min).

## teleprompter (scrolling script, often over camera recording)
- **Learn:** script sources (typing, paste, .txt/.rtf/.docx/.pdf import, Files, cloud drives); formatting (font, size, colour, line spacing, margins, cue markers); scroll modes (constant speed, voice tracking, tap or remote to advance, countdown); speed range and its unit (words per minute or points per second); mirror modes (horizontal for beam-splitter glass, vertical); eye-line position near the camera; recording over the prompt (camera, resolution, audio; text burned in or not); remote control (Bluetooth keyboard or pedal, Apple Watch, a second phone, game controller); external display or AirPlay output; maximum script length; autosave.
- **Ask:** scroll modes and the speed range and unit; voice tracking engine (on-device or Apple's server) and its languages; import formats; remotes and external displays supported; recording settings and whether the text is recorded; mirror modes; longest script the app must handle; where sample scripts and voice recordings for tests are.
- **Risks:** correctness — scroll speed tied to frames instead of time (runs twice as fast on a 120 Hz ProMotion screen, slows when frames drop), reading position lost on font-size change, rotation or edit, end-of-script behaviour, mirroring applied to the screen but not the external display or recording, right-to-left and CJK scripts, emoji; voice tracking — falls behind or jumps on repeated words, skipped lines and ad-libs, wrong locale, server recognition's ~1-minute limit, stops silently after an interruption, mic or speech permission denied must fall back to manual scroll; state — the screen auto-locking mid-read (`isIdleTimerDisabled` on while prompting, restored after), calls, Siri and Control Center mid-take, external display or remote disconnecting mid-session, unsaved edits on termination; memory/perf — dropped frames scrolling a long attributed script, camera + scroll + speech at once, heat on long takes; privacy — script text in logs, analytics or crash reports, speech audio sent off the device without saying so; money — premium speeds, voice tracking or watermark-free export reachable for free.
- **Checks:** unit — a time-based scroll model (offset from speed × elapsed time, equal at 60 and 120 Hz and under dropped frames), position anchored to a character index across font size, rotation and edits, speed-unit conversion, mirror transforms, an import parser per format on fixtures (UTF-8/UTF-16 txt, rtf, docx, pdf), autosave round trip, the voice-tracking matcher on transcript fixtures (repeats, skips, ad-libs, punctuation) with no microphone; simulator — voice tracking end to end from recorded audio files (`SFSpeechURLRecognitionRequest`) per supported language; ui — start, pause, speed, reset, countdown, mirror, remote keys sent as hardware keys (`typeKey` for `UIKeyCommand` bindings), rotation, Dynamic Type, a long-script scroll with a hitch metric (`XCTOSSignpostMetric.scrollingAndDecelerationMetric`), idle timer on while prompting; device — a 10-minute take with the script scrolling (dropped frames, thermal state, peak memory, take plays with audio in sync), the same script's scroll time measured on a 60 Hz and a 120 Hz phone, interruption mid-take ends with a playable file, external display connect and disconnect mid-session.
- **Human:** reading comfort at the app's speeds and eye-line on camera (taste, 5 min); a beam-splitter glass rig in mirror mode (hardware, 5 min); the real Bluetooth remote or pedal the app supports (hardware, 3 min); voice tracking with a real speaker, an accent and a noisy room (real person and place, 5 min); AirPlay or an external monitor (hardware, 3 min).

## location (CoreLocation, MapKit)
- **Risks:** permission levels (when-in-use/always/precise), background updates, battery, privacy of stored traces.
- **Checks:** unit — logic with simulated locations; sim — GPX routes.
- **Human:** real-world walk only if accuracy matters (10 min).

## on-device-ml (Core ML, Vision, Speech)
- **Risks:** model load memory and time, wrong-orientation input, failure paths (fail closed for privacy features), older devices without Neural Engine.
- **Checks:** unit — fixtures with expected outputs and thresholds, failure injection; device — load time and peak on the lowest device.
- **Human:** real-world variety (people, light) when output is user-facing (5 min).

## networking (URLSession, APIs, downloads)
- **Risks:** timeouts (explicit), retries, offline, slow network, decode failures on missing keys, cache staleness, secrets in the binary.
- **Checks:** unit — decoders with missing/extra keys, fixtures; Network Link Conditioner profiles on sim; static — no hard-coded secrets.
- **Human:** none.

## auth-security (Sign in with Apple, Face ID, Keychain)
- **Risks:** token refresh, sign-out clears data, Keychain vs UserDefaults, biometric fallback, account deletion (required by App Store rules).
- **Checks:** unit — token lifecycle, Keychain wrapper; ui — sign-out/delete flows.
- **Human:** one real Sign in with Apple (Apple login, 2 min).

## intents-shortcuts (App Intents, Siri)
- **Checks:** unit — intent perform paths; sim — `xcrun simctl` URL/shortcut launch cold/warm.
- **Human:** say the Siri phrase once (voice, 1 min).

## background-work (BGTaskScheduler, background modes)
- **Risks:** task expiry handler missing, work after suspension, declared modes unused (App Review).
- **Checks:** unit — task handlers with expiry; sim — `_simulateLaunchForTaskWithIdentifier` via debugger where available.

## extensions (share, keyboard, broadcast, widgets, notification service)
- **Risks:** per-extension memory limits, app-group hand-off, extension running without the app, release signing of app groups.
- **Checks:** unit — shared code in a framework tested once; device — extension peak memory.
- **Human:** invoke each extension from its system entry point once (system UI, 1 min each).

## foldable-split-view (foldables, iPad split view and multitasking, orientation lock)
- **Learn:** which devices fold, each display's size and orientation rules, which screens allow landscape and which are portrait-only, what each screen's layout is per display mode, and what happens to an open screen when the display changes (fold, unfold, split, rotation under a sheet).
- **Risks:** presentation — a sheet or cover opened in one orientation and dismissed in another leaves the window or the screen beneath in the wrong orientation (every dismissal path, including swipe and failed present); layout — a metric applied on one path only (dequeue or a second screen) and wrong in one display mode; state — fold or unfold while a screen is up, a reveal or cover that never ends if the display never settles; launch — the first frame in the wrong orientation when the app opens held sideways (the plist and the runtime mask must agree).
- **Checks:** unit — per display mode, the layout metric each path resolves to, read as the rendered frame of the real view; orientation mask decision as a pure function over window size and idiom; ui — rotate with a sheet up and dismiss by swipe and by its button, then check the orientation of the screen beneath; static — the plist orientation keys against the runtime orientation mask.
- **Human:** fold, unfold and hold the device open at each hinge angle with each screen open (device-only, 10 min); cold launch held sideways (2 min).
