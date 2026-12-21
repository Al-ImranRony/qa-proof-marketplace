#!/bin/bash
# Name environment failures in a log, one line each, from infra_patterns.tsv: infra_label.sh <log>
# Prints "infra: <label> — <hint>" per matching label, in table order; prints nothing for app/test failures.
LOG=${1:?usage: infra_label.sh <log>}; T="$(dirname "$0")/infra_patterns.tsv"
[ -f "$LOG" ] || exit 0
# A crash or memory kill of the app can also stop the runner or drop the connection: then it is the app, not infra.
CRASH='crashed|Terminating app|due to crash|jetsam|EXC_[A-Z_]+|signal [0-9]+|SIG(ABRT|SEGV|BUS|ILL|TRAP|KILL)|[.]ips'
grep -qE "$CRASH" "$LOG" && crash=1 || crash=0
grep -v '^#' "$T" | while IFS="$(printf '\t')" read -r label re hint; do
  case "$label" in runner_start|lost_connection) [ $crash = 1 ] && continue;; esac
  [ -n "$label" ] && grep -qE "$re" "$LOG" && echo "infra: $label — $hint"
done
exit 0
