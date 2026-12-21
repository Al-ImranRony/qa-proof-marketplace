#!/bin/bash
# QA-proof run memory for one project; files live in docs/qa-proof/ of the app's repo (override with QA_LEARN_DIR).
#   learn.sh run    <target> <tier> <changed-lines> <est-k> <actual-k> <est-h> <actual-h> <bugs> [escaped]
#   learn.sh lens   <target> <lens> <findings> <verified>          one row per S6 lens after verifying
#   learn.sh escape <target> <stage-or-lens> "<one-line symptom>"   a bug found after release-ready
#   learn.sh factor <tier>        median actual/estimate for the tier (needs 3 runs; else 1.00)
#   learn.sh report               calibration per tier, lens yield, escapes per stage/lens
set -u
ROOT=$(git rev-parse --show-toplevel 2>/dev/null || pwd); cd "$ROOT" || exit 1
D=${QA_LEARN_DIR:-docs/qa-proof}
RUNS=$D/runs.tsv; LENS=$D/lens-yield.tsv; ESC=$D/escapes.tsv; NOW=$(date +%Y-%m-%d)
init() { mkdir -p "$D"   # files are created on the first write only; reads of a new project change nothing
  [ -f "$RUNS" ] || printf 'date\ttarget\ttier\tlines\test_k\tactual_k\test_h\tactual_h\tbugs\tescaped\n' > "$RUNS"
  [ -f "$LENS" ] || printf 'date\ttarget\tlens\tfindings\tverified\n' > "$LENS"
  [ -f "$ESC" ] || printf 'date\ttarget\tmissed_by\tsymptom\n' > "$ESC"; }
num() { case "$1" in ''|*[!0-9.]*) echo "not a number: $1" >&2; exit 2;; esac; }
tier() { case "$(echo "$1" | tr A-Z a-z)" in light) echo Light;; standard) echo Standard;; full) echo Full;; *) echo "not a tier (Light, Standard, Full): $1" >&2; return 1;; esac; }
median() { sort -n | awk '{a[NR]=$1} END{if(NR==0){print "";exit} print (NR%2?a[(NR+1)/2]:(a[NR/2]+a[NR/2+1])/2)}'; }
case "${1:-}" in
  run) [ $# -ge 9 ] || { sed -n 3p "$0"; exit 2; }
    for v in "$4" "$5" "$6" "$7" "$8" "$9" "${10:-0}"; do num "$v"; done
    T=$(tier "$3") || exit 2; init
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$NOW" "$2" "$T" "$4" "$5" "$6" "$7" "$8" "$9" "${10:-0}" >> "$RUNS"
    echo "recorded run: $2 $T · tokens $6k of $5k · hours $8 of $7";;
  lens) [ $# -ge 5 ] || { sed -n 4p "$0"; exit 2; }; num "$4"; num "$5"; init
    printf '%s\t%s\t%s\t%s\t%s\n' "$NOW" "$2" "$3" "$4" "$5" >> "$LENS"; echo "recorded lens: $3 $5/$4 verified";;
  escape) [ $# -ge 4 ] || { sed -n 5p "$0"; exit 2; }; init
    printf '%s\t%s\t%s\t%s\n' "$NOW" "$2" "$3" "$(echo "$4" | tr '\t\n' '  ')" >> "$ESC"; echo "recorded escape: missed by $3";;
  factor) T=$(tier "${2:?tier}") || exit 2; [ -f "$RUNS" ] || { echo "1.00 0"; exit 0; }
    R=$(awk -F'\t' -v t="$T" 'NR>1 && $3==t && $5>0 {print $6/$5}' "$RUNS")
    n=$(echo "$R" | grep -c .); if [ "$n" -lt 3 ]; then echo "1.00 0"; else m=$(echo "$R" | tail -8 | median)
      awk -v m="$m" -v n="$n" 'BEGIN{if(m<0.5)m=0.5; if(m>2)m=2; printf "%.2f %d\n", m, n}'; fi;;
  report) [ -f "$RUNS" ] || { echo "no runs recorded yet in $D"; exit 0; }
    echo "calibration (actual/estimate, last 8 runs per tier):"
    for T in Light Standard Full; do set -- $(bash "$0" factor "$T"); [ "$2" -gt 0 ] && echo "  $T: x$1 tokens over $2 runs" || echo "  $T: fewer than 3 runs, estimates uncalibrated"; done
    echo "lens yield (verified / findings, runs with 0 verified):"
    awk -F'\t' 'NR>1{f[$3]+=$4; v[$3]+=$5; r[$3]++; if($5==0) z[$3]++} END{for(l in f) printf "  %s: %d/%d over %d runs, %d empty\n", l, v[l], f[l], r[l], z[l]+0}' "$LENS" | sort
    awk -F'\t' 'NR>1{print $3}' "$LENS" | sort -u | while read -r l; do
      last=$(awk -F'\t' -v l="$l" 'NR>1 && $3==l {print $5}' "$LENS" | tail -4)
      [ "$(echo "$last" | grep -c .)" -ge 4 ] && [ "$(echo "$last" | grep -cvx 0)" -eq 0 ] && echo "  suggest: $l found nothing in its last 4 runs: run it only when it is a focus lens or a pack risk names it (user's OK)"
    done
    echo "escapes (bugs found after release-ready), by the stage or lens that missed them:"
    awk -F'\t' 'NR>1{c[$3]++} END{for(k in c) printf "  %s: %d\n", k, c[k]}' "$ESC" | sort -t: -k2 -rn
    [ "$(awk 'END{print NR-1}' "$ESC")" -eq 0 ] && echo "  none recorded"; exit 0;;
  *) sed -n 2,8p "$0"; exit 2;;
esac
