#!/usr/bin/env bash
set -euo pipefail
# Zensical holder omkring 4,8 GB plus filcache på de rigtige data; uden loft sender det maskinen i swap. Er under 9 GB ledige, bruges det lave loft, som byggeriet lige netop kan være i. Uden systemd (CI) bygges der uden loft.
if [[ -z ${LEGOLEZE_BUILD_LOFT:-} ]]; then
  graenser=(-p MemoryHigh=7G -p MemoryMax=8G -p MemorySwapMax=2G)
  ledig=$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo 2>/dev/null || true)
  if ((${ledig:-0} < 9 * 1024 * 1024)); then
    graenser=(-p MemoryHigh=5G -p MemoryMax=6G -p MemorySwapMax=1G)
  fi
  loft=(systemd-run --user --scope --quiet --slice-inherit "${graenser[@]}" -p CPUQuota=400%)
  if "${loft[@]}" -- true 2>/dev/null; then
    echo "build.sh: ${graenser[*]} (MemAvailable ${ledig:-0} kB)" >&2
    LEGOLEZE_BUILD_LOFT=1 "${loft[@]}" -- bash "$0" "$@"
    exit
  fi
fi
web=$(realpath "$(dirname "$0")")
data=$(realpath "${1:-$web/..}")
ud=$(realpath -m "${2:-$web/build}")
uv run --project "$web" --locked python "$web/generator/generate.py" "$data" "$ud"
[[ $ud/.cache -nt $web/uv.lock ]] || rm -rf "$ud/.cache"
cd "$ud"
MALLOC_ARENA_MAX=1 MALLOC_MMAP_THRESHOLD_=65536 MALLOC_TRIM_THRESHOLD_=65536 uv run --project "$web" --locked zensical build --strict -f "$ud/zensical.toml"
