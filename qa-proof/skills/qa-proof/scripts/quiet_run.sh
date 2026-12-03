#!/bin/bash
# Run a command with its full log on disk; print only failure lines and the result: quiet_run.sh <name> -- <command...>
# Env: QA_MAX_MINUTES (stop after N minutes, print TIMEOUT, exit 124), QA_LOG_DIR (default docs/qa-proof/logs), QA_FAIL_RE, QA_IGNORE_RE, QA_COUNT_RE, QA_MAX (lines, default 40).
NAME=${1:?usage: quiet_run.sh <name> -- <command...>}; shift; [ "${1:-}" = "--" ] && shift
DIR=${QA_LOG_DIR:-docs/qa-proof/logs}; mkdir -p "$DIR"; [ -f "$DIR/.gitignore" ] || printf "*\n" > "$DIR/.gitignore"; LOG="$DIR/$NAME.log"  # logs can hold private data: never committable
FAIL=${QA_FAIL_RE:-'error:|[Ff]ailed|FAIL|panic:|Fatal|Exception|Sanitizer|crashed|Traceback'}
COUNT=${QA_COUNT_RE:-'Executed [0-9]+ tests|[0-9]+ (passed|failed)|Tests: |tests? (run|ran)'}
MAXMIN=${QA_MAX_MINUTES:-0}; TO="$DIR/.$NAME.timeout"; rm -f "$TO"
if [ "$MAXMIN" -gt 0 ] 2>/dev/null; then {
  "$@" > "$LOG" 2>&1 & PID=$!
  ( sleep $((MAXMIN*60)); touch "$TO"; pkill -TERM -P $PID; kill -TERM $PID; sleep 20; pkill -KILL -P $PID; kill -KILL $PID ) & W=$!
  wait $PID; RC=$?; pkill -P $W 2>/dev/null; kill $W 2>/dev/null; wait $W 2>/dev/null
  [ -f "$TO" ] && { rm -f "$TO"; echo "TIMEOUT after $MAXMIN min (cap from the tier): partial results only"; RC=124; }
} 2>/dev/null
else "$@" > "$LOG" 2>&1; RC=$?; fi
grep -E "$FAIL" "$LOG" | grep -vE "${QA_IGNORE_RE:-^$}" | sort | uniq -c | sort -rn | head -"${QA_MAX:-40}" | cut -c1-300
grep -E "$COUNT" "$LOG" | tail -1
echo "exit $RC · log $LOG"
exit $RC
