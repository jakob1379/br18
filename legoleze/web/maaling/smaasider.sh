#!/usr/bin/env bash
set -euo pipefail
# smaasider.sh ANTAL: bygger ANTAL små sider med sitets egen opsætning under de lave lofter fra build.sh og måler det. Viser, hvor mange sider ét byggeri kan have, og hvad en side koster i hukommelse uden indhold.
antal=$1
web=$(realpath "$(dirname "$0")/..")
ud=${TMPDIR:-/tmp}/smaasider-$antal
rm -rf "$ud"
mkdir -p "$ud/docs/dok"
sed -e '/^nav = \[/,/^\]/c nav = [{ Forside = "index.md" }]' -e '/^extra_css/d' "$web/zensical.toml" >"$ud/zensical.toml"
printf '# Forside\n\n[Første dokument](dok/d000001.md)\n' >"$ud/docs/index.md"
awk -v n="$antal" -v mappe="$ud/docs/dok" 'BEGIN {
  for (i = 1; i <= n; i++) {
    fil = sprintf("%s/d%06d.md", mappe, i)
    printf "# Bekendtgørelse nr. %d om prøvesider\n\nBEK nr. %d af 01/01/2020 · Bekendtgørelse · Prøveministeriet\n\n## Oplysninger { #oplysninger data-search-exclude }\n\n| Felt | Værdi |\n|---|---|\n| Nummer | %d |\n| Status | Gældende |\n\n## Tekst { #tekst data-search-exclude }\n\nTeksten er ikke hentet. Næste: [dokument](d%06d.md#tekst).\n", i, i, i, i % n + 1 >fil
    close(fil)
  }
}'
"$web/maaling/maal.sh" "smaasider-$antal" systemd-run --user --scope --quiet --slice-inherit -p MemoryHigh=5G -p MemoryMax=6G -p MemorySwapMax=1G -p CPUQuota=400% -- \
  uv run --project "$web" --locked zensical build --strict -f "$ud/zensical.toml"
tail -n 2 "${TMPDIR:-/tmp}/smaasider-$antal.log"
