#!/bin/bash
# Build once and run iOS tests quietly for any Xcode setup: ios_test.sh [options] [Target/Suite[/test] ...]
# Options: --all (whole target) --ui (UI test target) --device <udid> --tsan --asan --coverage --iterations N --nobuild --build-only --tag <name>
#          --max-minutes N (stop the test step after N minutes, print TIMEOUT, exit 124; env QA_MAX_MINUTES)
# Settings come from the qa-proof settings file's config block (ios_container, ios_scheme, ios_sim, ios_test_target,
# ios_uitest_target, ios_testplan, ios_flags); env QA_SCHEME/QA_SIM/QA_DEVICE/QA_FLAGS override them.
ROOT=$(git rev-parse --show-toplevel 2>/dev/null || pwd); cd "$ROOT" || exit 1
AD=""; for f in qa-proof.md docs/qa-proof/PROJECT.md; do [ -f "$f" ] && AD=$f && break; done
CFG=$([ -n "$AD" ] && awk '/^```qa-proof/{f=1;next} /^```/{f=0} f' "$AD")
get() { echo "$CFG" | awk -v k="$1" '$1==k{$1="";sub(/^ /,"");print;exit}'; }
on() { [ "$(get "$1")" = on ]; }
if [ -z "${DEVELOPER_DIR:-}" ] && xcode-select -p 2>/dev/null | grep -q CommandLineTools; then
  X=$(ls -d /Applications/Xcode*.app 2>/dev/null | sort | tail -1); [ -n "$X" ] && export DEVELOPER_DIR="$X/Contents/Developer"; fi
CONT=$(get ios_container); SCHEME=${QA_SCHEME:-$(get ios_scheme)}; SIM=${QA_SIM:-$(get ios_sim)}; DEV=${QA_DEVICE:-}
TT=$(get ios_test_target); UT=$(get ios_uitest_target); PLAN=$(get ios_testplan); EXTRA="${QA_FLAGS:-$(get ios_flags)}"
ALL=0; UI=0; SAN=(); COV=(); IT=(); NOBUILD=0; BUILDONLY=0; TAG=run; ONLY=(); MAXMIN=${QA_MAX_MINUTES:-0}
while [ $# -gt 0 ]; do case "$1" in
  --ui) UI=1;; --device) DEV=$2; shift;; --tsan) SAN=(-enableThreadSanitizer YES);; --asan) SAN=(-enableAddressSanitizer YES);;
  --coverage) COV=(-enableCodeCoverage YES);; --iterations) IT=(-test-iterations "$2"); shift;; --nobuild) NOBUILD=1;;
  --build-only) BUILDONLY=1;; --all) ALL=1;; --max-minutes) MAXMIN=$2; shift;; --tag) TAG=$2; shift;; *) [ -n "$1" ] && ONLY+=("$1");; esac; shift; done
[ -z "$CONT" ] && CONT=$(find . -maxdepth 3 -name '*.xcworkspace' -not -path '*.xcodeproj/*' -not -path './Pods/*' | head -1)
[ -z "$CONT" ] && CONT=$(find . -maxdepth 3 -name '*.xcodeproj' -not -path './Pods/*' | head -1)
[ -z "$CONT" ] && { echo "No Xcode workspace or project found; set ios_container."; exit 2; }
case "$CONT" in *.xcworkspace) KIND=-workspace;; *) KIND=-project;; esac
[ -z "$SCHEME" ] && { echo "Set ios_scheme in the settings file (ios_discover.sh lists the schemes)."; exit 2; }
if [ -n "$DEV" ]; then DEST="platform=iOS,id=$DEV"; else
  [ -z "$SIM" ] && on dedicated_sim && SIM=$(python3 -I "$(dirname "$0")/ios_sim.py" ensure default | sed -n 's/^UDID=//p')
  [ -z "$SIM" ] && SIM=$(xcrun simctl list devices available | grep -E 'iPhone' | tail -1 | grep -oE '[0-9A-F-]{36}')
  DEST="platform=iOS Simulator,id=$SIM"; fi
OUT=docs/qa-proof/logs/$TAG; mkdir -p "$OUT"; [ -f docs/qa-proof/logs/.gitignore ] || printf "*\n" > docs/qa-proof/logs/.gitignore; LOG=$OUT/xcodebuild.log; LOCK=docs/qa-proof/logs/.build.lock
until mkdir "$LOCK" 2>/dev/null; do sleep 10; done; trap 'rmdir "$LOCK"' EXIT
DD="${QA_DD:-$HOME/Library/Developer/Xcode/DerivedData/QAProof-$(echo "$SCHEME" | tr -c 'A-Za-z0-9\n' '-')}"
COMMON=("$KIND" "$CONT" -scheme "$SCHEME" -destination "$DEST" -derivedDataPath "$DD")
[ -f "$(dirname "$CONT")/Package.resolved" ] || [ -n "$(find "$CONT" -name Package.resolved 2>/dev/null | head -1)" ] && COMMON+=(-disableAutomaticPackageResolution -onlyUsePackageVersionsFromResolvedFile)
[ -n "$PLAN" ] && COMMON+=(-testPlan "$PLAN")
[ -n "$DEV" ] && COMMON+=(-allowProvisioningUpdates)
T=$TT; [ $UI -eq 1 ] && T=$UT
SEL=(); for s in "${ONLY[@]}"; do case "$s" in */*) SEL+=("-only-testing:$s");; *) SEL+=("-only-testing:${T:+$T/}$s");; esac; done
[ ${#ONLY[@]} -eq 0 ] && [ $BUILDONLY -eq 0 ] && [ $ALL -eq 0 ] && { echo "Name suites to run, or pass --all for the whole target."; exit 2; }
[ ${#ONLY[@]} -eq 0 ] && [ -n "$T" ] && SEL=("-only-testing:$T")
if [ $NOBUILD -eq 0 ] && ! xcodebuild "${COMMON[@]}" "${SAN[@]}" "${COV[@]}" $EXTRA build-for-testing > "$LOG" 2>&1; then
  on infra_labels && bash "$(dirname "$0")/infra_label.sh" "$LOG"; echo "BUILD FAILED"; grep -E "error:" "$LOG" | sed -E "s|$PWD/||" | sort -u | head -30 | cut -c1-260; exit 1; fi
[ $BUILDONLY -eq 1 ] && { echo "build ok · log $LOG"; exit 0; }
# fresh_start on: whole-target runs on a QAProof simulator start as a first install (ios_sim.py reset)
if [ -z "$DEV" ] && [ ${#ONLY[@]} -eq 0 ] && on fresh_start; then BID=$(get ios_bundle_id)
  python3 -I "$(dirname "$0")/ios_sim.py" reset "$SIM" --dd "$DD" ${BID:+--bundle "$BID"}; fi
rm -rf "$OUT/result.xcresult"
# wall-clock cap: a watchdog stops the test step and marks the run as timed out
capped() { if [ "${MAXMIN:-0}" -le 0 ] 2>/dev/null; then "$@"; return $?; fi
  rm -f "$OUT/.timeout"; "$@" & local pid=$! w
  ( sleep $((MAXMIN*60)); touch "$OUT/.timeout"; pkill -TERM -P $pid; kill -TERM $pid; sleep 20; pkill -KILL -P $pid; kill -KILL $pid ) 2>/dev/null & w=$!
  { wait $pid; } 2>/dev/null; local rc=$?; pkill -P $w 2>/dev/null; kill $w 2>/dev/null; wait $w 2>/dev/null
  [ -f "$OUT/.timeout" ] && { rm -f "$OUT/.timeout"; return 124; }; return $rc; }
T0=$(date -u +%Y-%m-%dT%H:%M:%SZ)
capped xcodebuild "${COMMON[@]}" "${SAN[@]}" "${COV[@]}" "${IT[@]}" $EXTRA "${SEL[@]}" -resultBundlePath "$OUT/result.xcresult" test-without-building > "$LOG" 2>&1; RC=$?
[ $RC -eq 124 ] && echo "TIMEOUT after $MAXMIN min (cap from the tier): partial results only"
on meter && printf '%s\t%s\t%s\n' "$T0" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$TAG" >> docs/qa-proof/logs/timings.tsv
on infra_labels && bash "$(dirname "$0")/infra_label.sh" "$LOG"
grep -E ": error: |Test Case .* failed|WARNING: ThreadSanitizer|ERROR: AddressSanitizer|crashed|Restarting after|App Hang|Fatal error" "$LOG" | grep -v "returned error" | sed -E "s|$PWD/||" | sort | uniq -c | sort -rn | head -40 | cut -c1-300
grep -E "Executed [0-9]+ tests?" "$LOG" | tail -1
# a crashed test host only logs "Restarting after": print the cause from the crash reports since the run began
[ -z "$DEV" ] && grep -q "Restarting after" "$LOG" && python3 -I "$(dirname "$0")/crash_brief.py" --since "$T0" --sim "$SIM" ${QA_CRASH_DIR:+--dir "$QA_CRASH_DIR"}
[ ${#COV[@]} -gt 0 ] && xcrun xccov view --report "$OUT/result.xcresult" 2>/dev/null | grep -E '\.(swift|m|mm) ' | awk '{print $NF, $1}' | sort -n > "$OUT/coverage.txt" && echo "coverage rows: $(wc -l < "$OUT/coverage.txt") → $OUT/coverage.txt"
echo "exit $RC · log $LOG"; exit $RC
