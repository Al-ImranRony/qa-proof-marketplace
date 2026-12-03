#!/bin/bash
# Run a command with its full log on disk; print only failure lines and the result: quiet_run.sh <name> -- <command...>
# Env: QA_LOG_DIR (default docs/qa-proof/logs), QA_FAIL_RE, QA_IGNORE_RE, QA_COUNT_RE, QA_MAX (lines, default 40).
NAME=${1:?usage: quiet_run.sh <name> -- <command...>}; shift; [ "${1:-}" = "--" ] && shift
DIR=${QA_LOG_DIR:-docs/qa-proof/logs}; mkdir -p "$DIR"; LOG="$DIR/$NAME.log"
FAIL=${QA_FAIL_RE:-'error:|[Ff]ailed|FAIL|panic:|Fatal|Exception|Sanitizer|crashed|Traceback'}
COUNT=${QA_COUNT_RE:-'Executed [0-9]+ tests|[0-9]+ (passed|failed)|Tests: |tests? (run|ran)'}
"$@" > "$LOG" 2>&1; RC=$?
grep -E "$FAIL" "$LOG" | grep -vE "${QA_IGNORE_RE:-^$}" | sort | uniq -c | sort -rn | head -"${QA_MAX:-40}" | cut -c1-300
grep -E "$COUNT" "$LOG" | tail -1
echo "exit $RC · log $LOG"
exit $RC
