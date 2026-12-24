#!/usr/bin/env bash
set -euo pipefail
web=$(realpath "$(dirname "$0")")
data=$(realpath "${1:-$web/..}")
ud=$(realpath -m "${2:-$web/build}")
uv run --project "$web" --locked python "$web/generator/generate.py" "$data" "$ud"
uv run --project "$web" --locked zensical build --strict -f "$ud/zensical.toml"
