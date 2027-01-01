#!/usr/bin/env bash
# Re-vendor Deep Chat: scripts/update_deepchat.sh [VERSION]   (default: the version in VERSION.json)
#
# Downloads the npm tarball with `npm pack` (no install, no lifecycle scripts) into a fresh temp
# directory, checks it against the registry's dist.integrity, and copies dist/deepChat.bundle.js
# to docs-site/docs/assets/vendor/deep-chat/deepChat.bundle.mjs. Then review the diff, update
# VERSION.json (version, integrity, sha256, bytes, dates) and LICENSE if the inlined packages
# changed, and rerun the widget tests (node --test tests/widget/*.test.mjs; uv run pytest
# tests/test_vendor.py tests/test_widget_smoke.py). tests/test_vendor.py pins the sha256, so it fails
# until VERSION.json and the test agree with the new file.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENDOR="$ROOT/docs-site/docs/assets/vendor/deep-chat"
VERSION="${1:-$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$VENDOR/VERSION.json")}"
[[ $VERSION =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "bad version: $VERSION" >&2; exit 1; }

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
(cd "$WORK" && npm pack "deep-chat@$VERSION" --ignore-scripts --silent >/dev/null)
TARBALL="$WORK/deep-chat-$VERSION.tgz"

expected="$(npm view "deep-chat@$VERSION" dist.integrity)"
actual="sha512-$(openssl dgst -sha512 -binary "$TARBALL" | base64 | tr -d '\n')"
[[ $expected == "$actual" ]] || { echo "integrity mismatch: registry $expected, tarball $actual" >&2; exit 1; }

tar -xzf "$TARBALL" -C "$WORK" package/dist/deepChat.bundle.js package/LICENSE package/package.json
cp "$WORK/package/dist/deepChat.bundle.js" "$VENDOR/deepChat.bundle.mjs"

echo "deep-chat $VERSION"
echo "  integrity  $actual"
echo "  sha256     $(sha256sum "$VENDOR/deepChat.bundle.mjs" | cut -d' ' -f1)"
echo "  bytes      $(wc -c <"$VENDOR/deepChat.bundle.mjs")"
echo "  deps       $(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("dependencies"))' "$WORK/package/package.json")"
grep -q 'validateLink=()=>!0' "$VENDOR/deepChat.bundle.mjs" \
  || echo "  NOTE: validateLink override gone - upstream may now filter links; re-check the glue's escaping"
echo "Now update VERSION.json (and LICENSE if the dependencies changed), then rerun the widget tests."
