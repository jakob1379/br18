#!/usr/bin/env bash
set -euo pipefail
# maal_tjek.sh: prøver maal.sh's stopur på to stedfortrædere. Et byggeri, hvis første proces slutter, må ikke stoppes; et, der står stille, skal stoppes. Tager ca. 40 s og bruger sin egen lås.
maal=$(dirname "$(realpath "$0")")/maal.sh
TMPDIR=$(mktemp -d)
export TMPDIR MAAL_STALL=6 MAAL_LOCK=$TMPDIR/lock
trap 'rm -rf "$TMPDIR"' EXIT
arbejder='timeout 10 bash -c "while :; do :; done"; end=$((SECONDS+16)); while ((SECONDS<end)); do for ((i=0;i<30000;i++)); do :; done; sleep 0.2; done'
i_gang=$("$maal" i_gang bash -c "$arbejder")
stille=$("$maal" stille sleep 40)
printf '%s\n%s\n' "$i_gang" "$stille"
[[ $i_gang == *$'exit=0\tok\t'* ]] || { echo "FEJL: et byggeri i gang blev stoppet"; exit 1; }
[[ $stille == *$'exit=143\tgået i stå\t'* ]] || { echo "FEJL: et byggeri, der står stille, blev ikke stoppet"; exit 1; }
for n in i_gang stille; do [[ $(<"$TMPDIR/$n.resultat") == "${!n}" ]] || { echo "FEJL: $n.resultat"; exit 1; }; done
MAAL_STALL=08 "$maal" ugyldig true 2>/dev/null && { echo "FEJL: MAAL_STALL=08 blev taget"; exit 1; }
echo OK
