#!/usr/bin/env bash
set -uo pipefail
# maal.sh NAVN KOMMANDO...: tid, højeste sum af processernes resident memory (prøve hvert 2. sekund) og om byggeriet går i stå (ingen CPU i MAAL_STALL s, ellers 120; uret starter også forfra, når en proces slutter). Tager selv låsen; loggen står i $TMPDIR/NAVN.log og resultatlinjen i NAVN.resultat. MAAL_LOCK vælger en anden lås. Cgroup'ens memory.peak duer ikke som mål: filcachen fylder den op til MemoryHigh.
navn=$1; shift
stall=${MAAL_STALL:-120}
[[ $stall =~ ^[1-9][0-9]*$ ]] || { echo "MAAL_STALL skal være et helt tal over 0: $stall" >&2; exit 2; }
log=${TMPDIR:-/tmp}/$navn.log
exec 9>"${MAAL_LOCK:-/tmp/legoleze-web.lock}"
flock 9
start=$(date +%s)
setsid "$@" >"$log" 2>&1 9>&- &
sid=$!
rss_max=0 cpu_sidst=0 cpu_tid=$start udfald=ok
while kill -0 "$sid" 2>/dev/null; do
  sleep 2
  rss=0 cpu=0
  for pid in $(ps -o pid= -s "$sid" 2>/dev/null); do
    r=$(awk '/^VmRSS:/ {print $2}' "/proc/$pid/status" 2>/dev/null)
    c=$(awk '{print $14+$15}' "/proc/$pid/stat" 2>/dev/null)
    rss=$((rss + ${r:-0})) cpu=$((cpu + ${c:-0}))
  done
  ((rss > rss_max)) && rss_max=$rss
  nu=$(date +%s)
  if ((cpu > cpu_sidst + 50 || cpu < cpu_sidst)); then cpu_sidst=$cpu cpu_tid=$nu; fi
  if ((nu - cpu_tid > stall)); then
    udfald="gået i stå"
    kill -TERM -- -"$sid"
    sleep 3
    kill -KILL -- -"$sid" 2>/dev/null
  fi
done
wait "$sid"
printf '%s\texit=%s\t%s\t%s s\trss_max=%s MB\t%s\n' "$navn" "$?" "$udfald" "$(($(date +%s) - start))" "$((rss_max / 1024))" "$log" | tee "${log%.log}.resultat"
