#!/usr/bin/env bash
set -euo pipefail
# Byggeriet af de rigtige data bruger omkring 5,6 GB; uden loft sender det maskinen i swap. Uden systemd (CI) bygges der uden loft.
if [[ -z ${LEGOLEZE_BUILD_LOFT:-} ]]; then
  loft=(systemd-run --user --scope --quiet -p MemoryHigh=5G -p MemoryMax=6G -p MemorySwapMax=1G -p CPUQuota=400%)
  cgroup=$(cat /proc/self/cgroup 2>/dev/null || true)
  [[ $cgroup == */user@*.service/*.slice/* ]] && loft+=(--slice="$(grep -o '[^/]*\.slice' <<<"$cgroup" | tail -1)")
  if "${loft[@]}" -- true 2>/dev/null; then
    LEGOLEZE_BUILD_LOFT=1 exec "${loft[@]}" -- bash "$0" "$@"
  fi
fi
web=$(realpath "$(dirname "$0")")
data=$(realpath "${1:-$web/..}")
ud=$(realpath -m "${2:-$web/build}")
uv run --project "$web" --locked python "$web/generator/generate.py" "$data" "$ud"
uv run --project "$web" --locked zensical build --strict -f "$ud/zensical.toml"
