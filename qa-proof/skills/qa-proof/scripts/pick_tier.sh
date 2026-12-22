#!/bin/bash
# Suggest a QA-proof tier per module from the change since a base ref:
#   pick_tier.sh <base-ref> [path] [adapter]
#   pick_tier.sh <base-ref> --scope <SCOPE.md> [adapter]   (size the run on a test brief's paths only)
set -u; set -f
USAGE="usage: pick_tier.sh <base-ref> [path | --scope <SCOPE.md>] [adapter]"
BASE=${1:?$USAGE}; ONLY=${2:-}; AD=${3:-}; SCOPE=
if [ "$ONLY" = "--scope" ]; then SCOPE=${3:?$USAGE}; AD=${4:-}; ONLY=; fi
[ -n "$SCOPE" ] && [ -f "$SCOPE" ] && SCOPE=$(cd "$(dirname "$SCOPE")" && pwd)/$(basename "$SCOPE")
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(git rev-parse --show-toplevel) || exit 1; cd "$ROOT" || exit 1
if [ -z "$AD" ]; then for f in qa-proof.md docs/qa-proof/PROJECT.md; do [ -f "$f" ] && AD=$f && break; done; fi
[ -z "$AD" ] && { echo "No adapter (qa-proof.md or docs/qa-proof/PROJECT.md): create it from the skill's templates/PROJECT.md."; exit 2; }
git rev-parse -q --verify "$BASE^{commit}" >/dev/null || { echo "Unknown base ref: $BASE"; exit 2; }
CFG=$(awk '/^```qa-proof/{f=1;next} /^```/{f=0} f' "$AD")
get() { echo "$CFG" | awk -v k="$1" '$1==k{$1="";sub(/^ /,"");print;exit}'; }
LIGHT=$(get light_max_lines); LIGHT=${LIGHT:-300}
FULL=$(get full_min_lines); FULL=${FULL:-3000}
MAXM=$(get max_minutes)
EXT=$(get source_ext); EXT=${EXT:-swift m h}
EXTRE="\\.($(echo $EXT | tr ' ' '|'))\$"
RISKS=$(echo "$CFG" | awk '$1=="risk"{print $2}')
CALLBACK_RE='PHPhotoLibrary|performChanges|AVCaptureSession|AVCaptureDevice|UNUserNotificationCenter|URLSession|completionHandler|asyncAfter|addObserver|UIActivityViewController|PHPickerViewController|UIDocumentPickerViewController'
EXTRA_CB=$(echo "$CFG" | awk '$1=="callback_api"{for(i=2;i<=NF;i++) printf "|%s", $i}')
CALLBACK_RE="$CALLBACK_RE$EXTRA_CB"

assess() { # name path ledger
  local name=$1 p=$2 ledger=$3 stat lines files added tier why
  # numstat is tab-separated: split on tabs so a path with a space stays one field
  stat=$(git diff --numstat "$BASE" -- $p | awk -F'\t' -v re="$EXTRE" '$3 ~ re')
  added=$({ git diff --name-only --diff-filter=A "$BASE" -- $p; git ls-files --others --exclude-standard -- $p; } | grep -cE "$EXTRE")
  [ -z "$stat" ] && [ "$added" -eq 0 ] && return 1
  lines=$(echo "$stat" | awk 'NF{a+=($1=="-"?0:$1)+($2=="-"?0:$2)} END{print a+0}')
  files=$(echo "$stat" | awk 'NF' | wc -l | tr -d ' ')
  if [ ! -f "$ledger" ] || ! grep -qi "harness validated at" "$ledger"; then
    if [ "$lines" -le "$LIGHT" ] && [ "$added" -eq 0 ]; then tier=Light; why="no harness yet, but a small change: existing tests only"
    else tier=Full; why="no validated harness yet"; fi
  elif [ "$lines" -gt "$FULL" ]; then tier=Full; why="$lines changed lines > $FULL"
  elif [ "$lines" -gt "$LIGHT" ] || [ "$added" -gt 0 ]; then tier=Standard; why="$lines changed lines, $added new files"
  else tier=Light; why="$lines changed lines, no new files"; fi
  echo "$name: $tier ($why; $files files changed; ledger $ledger)"
  size=$(git ls-files -- $p | grep -E "$EXTRE" | grep -viE "(^|/)(Pods|Carthage|Vendor|ThirdParty|External)/" | tr '\n' '\0' | xargs -0 cat 2>/dev/null | wc -l | tr -d ' ')
  if [ -f docs/qa-proof/history.tsv ] && measured=$(awk -F'\t' -v m="$name" -v t="$tier" '$1==m && $2==t' docs/qa-proof/history.tsv) && [ "$(echo "$measured" | grep -c .)" -ge 2 ]; then
    med() { echo "$measured" | cut -f"$1" | sort -n | awk '{a[NR]=$1} END{print (NR%2 ? a[(NR+1)/2] : (a[NR/2]+a[NR/2+1])/2)}'; }
    printf '  estimate: ~%dk tokens, ~$%.2f, ~%.1f h wall clock (median of %d past %s runs of %s)\n' \
      "$(med 4 | awk '{printf "%d", $1/1000+0.5}')" "$(med 5)" "$(med 6)" "$(echo "$measured" | grep -c .)" "$tier" "$name"
  else
  set -- $(bash "$HERE/learn.sh" factor "$tier" 2>/dev/null); CF=${1:-1.00}; CN=${2:-0}
  echo "$tier $size $lines ${MAXM:-0} $CF $CN" | awk '{t=$1; s=$2/12000; if(t=="Light") s=$3/300; if(s<0.3)s=0.3; if(s>3){s=3; split_note=1}
    k=(t=="Light"?150:(t=="Standard"?400:800))*s; h=(t=="Light"?4:(t=="Standard"?8:12))*(0.5+s/2); k=k*$5; h=h*$5
    printf "  estimate: ~%dk tokens (front-tier model ~%dk: judging, verifying, fixing; Sonnet ~%dk: reviews, matrix, tests; Haiku ~%dk: logs) · ~%.0f h wall clock, about a third of it unattended machine/device runs · module %d source lines\n", k, k*0.35, k*0.55, k*0.10, h, $2
    if($6>0) printf "  calibrated: x%.2f from this project'"'"'s last %d %s runs (learn.sh)\n", $5, ($6>8?8:$6), t; else print "  uncalibrated: pilot figures until 3 runs of this tier are recorded (learn.sh run)"
    printf "  budget: pause and ask at ~%dk tokens (1.25x) · test-run cap %d min (QA_MAX_MINUTES / --max-minutes) · monkey %d min · soak %d min\n", k*1.25, ((t=="Light"?15:(t=="Standard"?30:60))>$4?(t=="Light"?15:(t=="Standard"?30:60)):$4), (t=="Light"?5:(t=="Standard"?15:30)), (t=="Light"?0:(t=="Standard"?10:20))
    if(split_note) print "  note: too large for one run; split it into module lines in the settings file and run each module at its own tier"}'
  fi
  echo "$stat" | awk -F'\t' 'NF{print $3}' | while read -r f; do for r in $RISKS; do case $f in "$r"*) echo "  risk: $f";; esac; done; done | sort -u | head -40
  # system-callback code no risk line names: reviewers for concurrency and state must read it too
  echo "$stat" | awk -F'\t' 'NF{print $3}' | while read -r f; do
    hit=0; for r in $RISKS; do case $f in "$r"*) hit=1;; esac; done
    [ $hit -eq 0 ] && [ -f "$f" ] && grep -qE "$CALLBACK_RE" "$f" && echo "  callback code outside the risk lines (add a risk line, or confirm it is not risky): $f"
  done | sort -u | head -20
}

if [ -n "$SCOPE" ]; then
  [ -f "$SCOPE" ] || { echo "No test brief at $SCOPE: create it from the skill's templates/SCOPE.md."; exit 2; }
  SC=$(awk '/^```qa-proof-scope/{f=1;next} /^```/{f=0} f' "$SCOPE")
  sget() { echo "$SC" | awk -v k="$1" '$1==k{$1="";sub(/^ /,"");print;exit}'; }
  T=$(sget target); T=${T:-$(basename "$(dirname "$SCOPE")")}
  PS=$(echo "$SC" | awk '$1=="path"&&$2!=""{printf "%s ", $2}')
  # ledger: the brief's own line, else the ledger of the settings module holding its first path (its harness status counts)
  L=$(sget ledger); P1=${PS%% *}
  [ -z "$L" ] && L=$(echo "$CFG" | awk -v p="$P1" '$1=="module" && p!="" && index(p,$3)==1{print $4; exit}')
  L=${L:-$(dirname "$SCOPE")/LEDGER.md}
  EX=$(echo "$SC" | awk '$1=="exclude"&&$2!=""{printf ":(exclude)%s ", $2}')
  [ -z "$PS" ] && { echo "$SCOPE has no path lines: anchor the requirements first (SKILL.md step 1.3)."; exit 2; }
  assess "$T" "$PS$EX" "$L" || echo "$T: no source changes since $BASE in the brief's paths"
  OV=$(sget tier); [ -n "$OV" ] && echo "  tier override in the brief: $OV (use it; the line above is the size check)"
  # changed source files in the brief's modules that no brief path covers (step 1.4: ask or add a requirement)
  MP=$(echo "$CFG" | awk '$1=="module"{print $3}' | while read -r m; do for q in $PS; do case $q in ("$m"*) echo "$m";; esac; done; done | sort -u | tr '\n' ' ')
  if [ -n "$MP" ]; then
    git diff --name-only "$BASE" -- $MP $EX | grep -E "$EXTRE" | while read -r f; do
      hit=0; for q in $PS; do case $f in "$q"*) hit=1;; esac; done; [ $hit -eq 0 ] && echo "  unanchored change: $f"
    done | head -20
  fi
  exit 0
fi

MODS=$(echo "$CFG" | awk '$1=="module"{print $2, $3, $4}')
if [ -n "$ONLY" ]; then
  line=$(echo "$MODS" | awk -v p="$ONLY" 'index(p,$2)==1 || index($2,p)==1{print; exit}')
  if [ -n "$line" ]; then set -- $line; assess "$1" "$ONLY" "$3" || echo "$1: no source changes since $BASE"
  else n=$(basename "$ONLY"); assess "$n" "$ONLY" "docs/qa-proof/$n/LEDGER.md" || echo "$n: no source changes since $BASE"; fi
  exit 0
fi
any=0
while read -r name path ledger; do [ -z "$name" ] && continue; assess "$name" "$path" "$ledger" && any=1; done <<< "$MODS"
[ $any -eq 0 ] && echo "No module in $AD changed since $BASE."
paths=$(echo "$MODS" | awk '{printf "%s ", $2}')
other=$(git diff --name-only "$BASE" | grep -E "$EXTRE" | awk -v ps="$paths" 'BEGIN{n=split(ps,a," ")} {for(i=1;i<=n;i++) if(index($0,a[i])==1) next; c++} END{print c+0}')
[ "$other" -gt 0 ] && echo "unmapped: $other changed source files outside the adapter's modules (add module lines, or run with a path)"
exit 0
