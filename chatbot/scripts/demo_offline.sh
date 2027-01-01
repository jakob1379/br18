#!/usr/bin/env bash
# Offline end-to-end demo: Zensical site -> anchor map -> ingest into fake WeKnora -> BFF -> cited answer.
#
#   scripts/demo_offline.sh                    # run the scripted checks, then stop everything
#   DEMO_KEEP_RUNNING=1 scripts/demo_offline.sh  # ... then keep the servers up for a browser session
#
# Ports (127.0.0.1; override to run next to another instance): DOCS_PORT=8000 WEKNORA_PORT=8080
# WIDGET_PORT=8081 BFF_PORT=8787. Generated artifacts go to BUILD (default build/) and SITE_DIR
# (default docs-site/site/); background processes are stopped on exit.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

readonly DOCS_PORT="${DOCS_PORT:-8000}" WEKNORA_PORT="${WEKNORA_PORT:-8080}"
readonly WIDGET_PORT="${WIDGET_PORT:-8081}" BFF_PORT="${BFF_PORT:-8787}"
readonly SITE_URL="http://localhost:${DOCS_PORT}/"
BUILD="$(realpath -m "${BUILD:-build}")" SITE_DIR="$(realpath -m "${SITE_DIR:-docs-site/site}")"
readonly BUILD SITE_DIR LOGS="$BUILD/demo-logs"
# Per run, so concurrent demos do not collide. Zensical only writes inside docs-site/, so the
# site is built into a hidden directory there and then moved to SITE_DIR.
readonly DEMO_CONFIG="docs-site/zensical.demo.$$.toml" DEMO_SITE=".site.demo.$$"
readonly KB_ID="kb-legal-docs" AGENT_ID="agent-legal-docs"
readonly QUESTION="What is the cap on liability under the Master Services Agreement, and what is excluded from it?"
readonly FOLLOW_UP="How long do the confidentiality obligations survive?"

PIDS=()

log() { printf '\033[1m==> %s\033[0m\n' "$*"; }

cleanup() {
  local status=$?
  for pid in "${PIDS[@]}"; do kill "$pid" 2>/dev/null || true; done
  for pid in "${PIDS[@]}"; do wait "$pid" 2>/dev/null || true; done
  rm -rf "$DEMO_CONFIG" "docs-site/$DEMO_SITE"
  if [[ $status -ne 0 ]]; then
    printf '\nDemo FAILED (exit %d). Last log lines:\n' "$status" >&2
    for f in "$LOGS"/*.log; do [[ -f $f ]] && { echo "--- $f" >&2; tail -n 15 "$f" >&2; }; done
  fi
  exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT TERM

random_secret() { python3 -c 'import secrets; print(secrets.token_urlsafe(32))'; }

require_free_port() {
  if (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null; then
    echo "port $1 is already in use; stop whatever listens there first" >&2
    exit 1
  fi
}

start() {  # start NAME CMD... : run in the background, log to $LOGS/NAME.log
  local name=$1; shift
  "$@" >"$LOGS/$name.log" 2>&1 &
  PIDS+=("$!")
}

wait_http() {  # wait_http URL : poll until it answers 2xx (30 s max)
  for _ in $(seq 1 60); do
    curl -fsS -o /dev/null "$1" 2>/dev/null && return 0
    sleep 0.5
  done
  echo "timed out waiting for $1" >&2
  return 1
}

for port in $DOCS_PORT $WEKNORA_PORT $WIDGET_PORT $BFF_PORT; do require_free_port "$port"; done
mkdir -p "$LOGS"
uv sync --quiet

log "1/7 Build the Zensical site with site_url=$SITE_URL into $SITE_DIR (generated $DEMO_CONFIG)"
sed -E -e "s#^site_url = .*#site_url = \"$SITE_URL\"#" -e "s#^site_dir = .*#site_dir = \"$DEMO_SITE\"#" \
  docs-site/zensical.toml >"$DEMO_CONFIG"
grep -q "^site_url = \"$SITE_URL\"" "$DEMO_CONFIG" && grep -q "^site_dir = \"$DEMO_SITE\"" "$DEMO_CONFIG"
(cd docs-site && uv run --quiet zensical build --clean --strict -f "$(basename "$DEMO_CONFIG")")
rm -rf "$SITE_DIR" && mkdir -p "$(dirname "$SITE_DIR")" && mv "docs-site/$DEMO_SITE" "$SITE_DIR"
# The site's widget config assumes the BFF on :8787 for localhost; point it at this run's BFF.
sed -i "s#http://localhost:8787#http://localhost:$BFF_PORT#" "$SITE_DIR/assets/legalbot-config.js"

log "2/7 Build and validate build/anchor_map.json against site/search.json"
uv run --quiet python -m legalbot.anchors --docs docs-site/docs --site "$SITE_DIR" \
  --config "$DEMO_CONFIG" --out "$BUILD/anchor_map.json"

log "3/7 Start fake WeKnora on :$WEKNORA_PORT"
WEKNORA_KEY="sk-demo-$(random_secret)"
rm -f "$BUILD/anchor_store.json"
FAKE_WEKNORA_API_KEY="$WEKNORA_KEY" FAKE_WEKNORA_ORIGINS="http://localhost:$DOCS_PORT" SYSTEM_SIGNING_KEY="$(random_secret)" \
  start fake_weknora uv run --quiet python -m legalbot.mock.fake_weknora --host 127.0.0.1 --port "$WEKNORA_PORT"
wait_http "http://127.0.0.1:$WEKNORA_PORT/health"

log "4/7 Ingest the anchor map into WeKnora -> $BUILD/anchor_store.json"
WEKNORA_BASE_URL="http://127.0.0.1:$WEKNORA_PORT" WEKNORA_INGEST_KEY="$WEKNORA_KEY" \
  uv run --quiet python -m legalbot.ingest --anchor-map "$BUILD/anchor_map.json" \
  --store "$BUILD/anchor_store.json" --kb "$KB_ID" --docs docs-site/docs --poll-timeout 30 \
  >"$LOGS/ingest.log" 2>&1
grep -E "uploaded=|WARNING|ERROR" "$LOGS/ingest.log" | sed -E 's/^[A-Z]+ legalbot\.ingest: //'

log "5/7 Start the BFF (UPSTREAM_MODE=apikey) on :$BFF_PORT, docs on :$DOCS_PORT, widget demo on :$WIDGET_PORT"
SERVER_KEY="$(random_secret)"
UPSTREAM_MODE=apikey \
  WEKNORA_BASE_URL="http://127.0.0.1:$WEKNORA_PORT" WEKNORA_API_KEY="$WEKNORA_KEY" \
  WEKNORA_AGENT_ID="$AGENT_ID" WEKNORA_KB_ID="$KB_ID" \
  ANCHOR_STORE="$BUILD/anchor_store.json" DOCS_SITE_URL="$SITE_URL" \
  BFF_SECRET="$(random_secret)" BFF_SERVER_KEYS="$SERVER_KEY" \
  ALLOWED_ORIGINS="http://localhost:$DOCS_PORT,http://localhost:$WIDGET_PORT" \
  RATE_PER_MIN=30 RATE_PER_DAY=500 GLOBAL_DAILY_TURNS=1000 LOG_LEVEL=INFO \
  start bff uv run --quiet uvicorn legalbot.bff.app:app --host 127.0.0.1 --port "$BFF_PORT" \
  --no-server-header --no-proxy-headers  # client IPs come from TRUSTED_PROXIES, never uvicorn
# serve_static.py = http.server + .mjs MIME type + CORS on the widget modules (demo.html imports them).
start docs python3 scripts/serve_static.py "$DOCS_PORT" --bind 127.0.0.1 --directory "$SITE_DIR"
# The third-party demo page, pointed at this run's BFF and at the widget script on this run's docs site.
rm -rf "$BUILD/widget" && mkdir -p "$BUILD/widget" && cp widget/demo.html "$BUILD/widget/"
sed -i -e "s#http://localhost:8787#http://localhost:$BFF_PORT#g" \
  -e "s#http://localhost:8000/#http://localhost:$DOCS_PORT/#g" "$BUILD/widget/demo.html"
start widget python3 -m http.server "$WIDGET_PORT" --bind 127.0.0.1 --directory "$BUILD/widget"
wait_http "http://127.0.0.1:$BFF_PORT/healthz"
wait_http "http://127.0.0.1:$DOCS_PORT/contracts/msa/"
wait_http "http://127.0.0.1:$WIDGET_PORT/demo.html"
wait_http "http://127.0.0.1:$DOCS_PORT/assets/legalbot-widget.js"  # the script demo.html embeds
# ...and the lazily imported chat modules, which the widget fetches in CORS mode from other origins.
for asset in legalbot-chat.mjs legalbot-render.mjs vendor/deep-chat/deepChat.bundle.mjs; do
  headers=$(curl -fsS -o /dev/null -D - -H "Origin: http://localhost:$WIDGET_PORT" "http://127.0.0.1:$DOCS_PORT/assets/$asset" | tr -d '\r')
  grep -qi '^content-type: text/javascript' <<<"$headers" && grep -qi '^access-control-allow-origin: \*' <<<"$headers" \
    || { echo "assets/$asset is not served as a CORS-enabled JavaScript module" >&2; exit 1; }
done

log "6/7 Security smoke checks"
cors=$(curl -sS -o /dev/null -D - -X OPTIONS "http://127.0.0.1:$BFF_PORT/api/chat" \
  -H "Origin: http://localhost:$DOCS_PORT" -H "Access-Control-Request-Method: POST" \
  -H "Access-Control-Request-Headers: content-type" | tr -d '\r')
grep -qi "^access-control-allow-origin: http://localhost:$DOCS_PORT$" <<<"$cors" \
  || { echo "CORS preflight from the docs origin was not allowed" >&2; exit 1; }
foreign=$(curl -sS -o /dev/null -w '%{http_code}' -X POST "http://127.0.0.1:$BFF_PORT/api/chat" \
  -H "Origin: https://evil.example" -H "Content-Type: application/json" --data '{"message":"hi","conversation":null}')
[[ $foreign == 403 ]] || { echo "foreign Origin got HTTP $foreign, expected 403" >&2; exit 1; }
unauth=$(curl -sS -o /dev/null -w '%{http_code}' -X POST "http://127.0.0.1:$BFF_PORT/v1/chat/completions" \
  -H "Content-Type: application/json" --data '{"messages":[{"role":"user","content":"hi"}]}')
[[ $unauth == 401 ]] || { echo "/v1 without a server key got HTTP $unauth, expected 401" >&2; exit 1; }
echo "CORS allowlist, Origin enforcement and /v1 auth behave as expected"

log "7/7 Ask questions and verify answers, citations and deep links"
ask() {  # ask OUT_FILE QUESTION [CONVERSATION_TOKEN]
  python3 -c 'import json,sys; print(json.dumps({"message": sys.argv[1], "conversation": sys.argv[2] or None}))' \
    "$2" "${3:-}" >"$BUILD/request.json"
  curl -sS -N --fail-with-body --max-time 60 -X POST "http://127.0.0.1:$BFF_PORT/api/chat" \
    -H "Origin: http://localhost:$DOCS_PORT" -H "Content-Type: application/json" \
    --data-binary "@$BUILD/request.json" -o "$1"
  python3 scripts/check_stream.py sse "$1" --site-url "$SITE_URL" --site-dir "$SITE_DIR"
}
ask "$BUILD/answer1.sse" "$QUESTION"
token=$(python3 - "$BUILD/answer1.sse" <<'PY'
import json, sys
for block in open(sys.argv[1], encoding="utf-8").read().split("\n\n"):
    if block.startswith("event: meta\n"):
        print(json.loads(block.split("data: ", 1)[1])["conversation"])
        break
PY
)
ask "$BUILD/answer2.sse" "$FOLLOW_UP" "$token"

curl -sS --fail-with-body --max-time 60 -X POST "http://127.0.0.1:$BFF_PORT/v1/chat/completions" \
  -H "Authorization: Bearer $SERVER_KEY" -H "Content-Type: application/json" -H "X-Conversation: demo" \
  --data '{"model":"legalbot","messages":[{"role":"user","content":"Which law governs the Data Processing Agreement?"}]}' \
  -o "$BUILD/answer3.json"
python3 scripts/check_stream.py openai "$BUILD/answer3.json" --site-url "$SITE_URL" --site-dir "$SITE_DIR"

python3 - "$BUILD/answer1.sse" <<'PY'
import json, sys
done = [b for b in open(sys.argv[1], encoding="utf-8").read().split("\n\n") if b.startswith("event: done\n")][0]
data = json.loads(done.split("data: ", 1)[1])
print("\n" + data["answer"] + "\n")
for c in data["citations"]:
    print(f"  [{c['n']}] {c['url']}  ({c['section_title']})")
PY

log "Demo passed"
if [[ ${DEMO_KEEP_RUNNING:-0} == 1 ]]; then
  cat <<EOF

Servers are up (Ctrl-C to stop):
  docs site + widget   http://localhost:$DOCS_PORT/
  widget on 3rd-party  http://localhost:$WIDGET_PORT/demo.html
  BFF                  http://localhost:$BFF_PORT/api/config
EOF
  wait
fi
