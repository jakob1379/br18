#!/usr/bin/env bash
# Live end-to-end demo against a REAL WeKnora Lite v0.9.1 (single Go binary, SQLite, no Docker):
#   fake LLM -> WeKnora Lite -> admin + keys -> bootstrap (twice: idempotent) -> Zensical site +
#   anchor map -> ingest -> BFF in apikey AND embed mode -> chained questions -> check_stream.
#
#   scripts/demo_live_lite.sh                         # build Lite (cached), run, check, stop
#   WEKNORA_LITE_BIN=/src/WeKnora/WeKnora-lite scripts/demo_live_lite.sh   # skip the build
#   DEMO_KEEP_RUNNING=1 scripts/demo_live_lite.sh     # ... then keep everything up
#
# WeKnora Lite is built from WEKNORA_REF (default: cf7befb, the VERSION 0.9.1 tree every wire
# shape in this PoC was verified against; the v0.9.1 tag itself is 71c32af and was not tested)
# into $LEGALBOT_CACHE (default ~/.cache/legalbot) with `SKIP_FRONTEND=1 make build-lite`; that
# needs git, make, Go and a C compiler (CGO). WEKNORA_LITE_BIN must sit in a WeKnora checkout or
# Lite package: the binary reads config/ and migrations/sqlite/ from its working directory.
#
# Ports (127.0.0.1; override to run next to another instance): DOCS_PORT=8000 WEKNORA_PORT=8080
# LLM_PORT=8090 BFF_PORT=8787 (apikey mode) EMBED_BFF_PORT=8788 (embed mode).
# Everything generated goes to build/live-demo/ and docs-site/site-live/. Secrets (admin password,
# API keys, embed publish token, signing keys) are generated per run, kept in a private temp
# directory, never printed, and deleted on exit together with every background process.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

readonly WEKNORA_REPO="${WEKNORA_REPO:-https://github.com/Tencent/WeKnora.git}"
readonly WEKNORA_REF="${WEKNORA_REF:-cf7befb9686cd80d7f3637e19635a1bdc4708d0b}"
readonly CACHE="${LEGALBOT_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}/legalbot}"
readonly DOCS_PORT="${DOCS_PORT:-8000}" WEKNORA_PORT="${WEKNORA_PORT:-8080}" LLM_PORT="${LLM_PORT:-8090}"
readonly BFF_PORT="${BFF_PORT:-8787}" EMBED_BFF_PORT="${EMBED_BFF_PORT:-8788}"
readonly SITE_URL="http://localhost:${DOCS_PORT}/" ORIGIN="http://localhost:${DOCS_PORT}"
readonly WEKNORA_URL="http://127.0.0.1:${WEKNORA_PORT}" LLM_URL="http://127.0.0.1:${LLM_PORT}/v1"
readonly WORK="$ROOT/build/live-demo" CONFIG="docs-site/zensical.live.toml" SITE_DIR="docs-site/site-live"
readonly LOGS="$WORK/logs"
readonly QUESTION="What is the cap on liability?"
readonly FOLLOW_UP="And what is the super-cap for Data Protection Losses?"

PIDS=()
SECRETS=""

log() { printf '\033[1m==> %s\033[0m\n' "$*"; }
die() { echo "error: $*" >&2; exit 1; }

cleanup() {
  local status=$?
  for pid in "${PIDS[@]}"; do kill "$pid" 2>/dev/null || true; done
  for pid in "${PIDS[@]}"; do wait "$pid" 2>/dev/null || true; done
  [[ -n $SECRETS ]] && rm -rf "$SECRETS"
  rm -f "$CONFIG"
  if [[ $status -ne 0 ]]; then
    printf '\nLive demo FAILED (exit %d). Last log lines:\n' "$status" >&2
    for f in "$LOGS"/*.log; do [[ -f $f ]] && { echo "--- $f" >&2; tail -n 15 "$f" >&2; }; done
  fi
  exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT TERM

random_secret() { python3 -c 'import secrets, sys; print(secrets.token_hex(int(sys.argv[1])))' "$1"; }

require_free_port() {
  if (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null; then
    die "port $1 is already in use; stop whatever listens there or pick other *_PORT values"
  fi
}

start() {  # start NAME CMD... : run in the background, log to $LOGS/NAME.log
  local name=$1; shift
  "$@" >"$LOGS/$name.log" 2>&1 &
  PIDS+=("$!")
}

wait_http() {  # wait_http URL [SECONDS] : poll until it answers 2xx
  for _ in $(seq 1 $((${2:-30} * 2))); do
    curl -fsS -o /dev/null "$1" 2>/dev/null && return 0
    sleep 0.5
  done
  die "timed out waiting for $1"
}

json_field() {  # json_field FILE KEY... : print a nested JSON value (never echo secrets!)
  python3 - "$@" <<'PY'
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8"))
for key in sys.argv[2:]:
    value = value[int(key)] if isinstance(value, list) else value[key]
print(value)
PY
}

resolve_lite() {  # sets LITE_DIR: a WeKnora tree holding WeKnora-lite, config/ and migrations/
  if [[ -n ${WEKNORA_LITE_BIN:-} ]]; then
    [[ -x $WEKNORA_LITE_BIN ]] || die "WEKNORA_LITE_BIN=$WEKNORA_LITE_BIN is not executable"
    LITE_DIR="$(cd "$(dirname "$WEKNORA_LITE_BIN")" && pwd)"
    LITE_BIN="$LITE_DIR/$(basename "$WEKNORA_LITE_BIN")"
  else
    LITE_DIR="$CACHE/weknora-$WEKNORA_REF"
    LITE_BIN="$LITE_DIR/WeKnora-lite"
    if [[ ! -x $LITE_BIN ]]; then
      for tool in git make go; do command -v "$tool" >/dev/null || die "building Lite needs $tool"; done
      log "Building WeKnora Lite $WEKNORA_REF into $LITE_DIR (first run only; log: $LOGS/lite-build.log)"
      rm -rf "$LITE_DIR.tmp" && mkdir -p "$LITE_DIR.tmp"
      git -C "$LITE_DIR.tmp" init -q
      git -C "$LITE_DIR.tmp" fetch -q --depth 1 "$WEKNORA_REPO" "$WEKNORA_REF"
      git -C "$LITE_DIR.tmp" checkout -q FETCH_HEAD
      (cd "$LITE_DIR.tmp" && SKIP_FRONTEND=1 make build-lite) >"$LOGS/lite-build.log" 2>&1
      mv "$LITE_DIR.tmp" "$LITE_DIR"
    fi
  fi
  [[ -d $LITE_DIR/config && -d $LITE_DIR/migrations/sqlite ]] \
    || die "$LITE_DIR needs config/ and migrations/sqlite/ (a WeKnora checkout or Lite package)"
}

for port in "$DOCS_PORT" "$WEKNORA_PORT" "$LLM_PORT" "$BFF_PORT" "$EMBED_BFF_PORT"; do
  require_free_port "$port"
done
rm -rf "$WORK" && mkdir -p "$LOGS" "$WORK/lite-data/files"
SECRETS="$(mktemp -d)" && chmod 700 "$SECRETS"
uv sync --quiet
resolve_lite

log "1/9 Start the fake LLM (chat, embeddings, rerank) on :$LLM_PORT"
start fake_llm uv run --quiet python -m legalbot.mock.fake_llm --host 127.0.0.1 --port "$LLM_PORT"
wait_http "http://127.0.0.1:$LLM_PORT/health"

log "2/9 Start WeKnora Lite ($LITE_BIN) on :$WEKNORA_PORT with throwaway secrets"
# shellcheck disable=SC2016  # $1 is expanded by the inner bash
EDITION=lite DB_DRIVER=sqlite DB_PATH="$WORK/lite-data/weknora.db" RETRIEVE_DRIVER=sqlite \
  STREAM_MANAGER_TYPE=memory STORAGE_TYPE=local LOCAL_STORAGE_BASE_DIR="$WORK/lite-data/files" \
  SERVER_HOST=127.0.0.1 SERVER_PORT="$WEKNORA_PORT" GIN_MODE=release LOG_LEVEL=info ENV_FILE=/dev/null \
  WEKNORA_LANGUAGE=en-US \
  JWT_SECRET="$(random_secret 32)" SYSTEM_AES_KEY="$(random_secret 16)" SYSTEM_SIGNING_KEY="$(random_secret 32)" \
  SSRF_WHITELIST=127.0.0.1,localhost \
  start weknora_lite bash -c 'cd "$1" && exec "$2"' _ "$LITE_DIR" "$LITE_BIN"
wait_http "$WEKNORA_URL/health" 120

log "3/9 Register the admin, log in, create a full-access bootstrap key"
python3 - "$WEKNORA_URL" "$SECRETS" <<'PY'
import json, secrets, sys, urllib.request

base, out = sys.argv[1], sys.argv[2]

def call(path, body, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(base + path, json.dumps(body).encode(), headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)

account = {"username": "admin", "email": "admin@example.com", "password": secrets.token_urlsafe(24)}
call("/api/v1/auth/register", account)
login = call("/api/v1/auth/login", {"email": account["email"], "password": account["password"]})
tenant = login["active_tenant"]["id"]
key = call(f"/api/v1/tenants/{tenant}/api-keys", {"name": "bootstrap", "full_access": True}, login["token"])
# data.api_key is the stored, encrypted form ("enc:..."): it is NOT a usable key. data.token is.
for name, value in {"login.jwt": login["token"], "tenant": str(tenant), "admin.key": key["data"]["token"]}.items():
    with open(f"{out}/{name}", "w", encoding="utf-8") as fh:
        fh.write(value)
PY

log "4/9 Bootstrap models, KB, hardened agent, embed channel (run twice: the second creates nothing)"
bootstrap() {
  WEKNORA_BASE_URL="$WEKNORA_URL" WEKNORA_ADMIN_KEY="$(<"$SECRETS/admin.key")" \
    LLM_BASE_URL="$LLM_URL" LLM_API_KEY=fake LLM_MODEL=fake-llm \
    EMBED_BASE_URL="$LLM_URL" EMBED_MODEL=fake-embedding EMBED_DIM=256 \
    RERANK_BASE_URL="$LLM_URL" RERANK_MODEL=fake-rerank EMBED_ALLOWED_ORIGINS="$ORIGIN" \
    uv run --quiet python -m legalbot.bootstrap --env-out "$WORK/weknora.env"
}
bootstrap >"$SECRETS/bootstrap.out" 2>"$LOGS/bootstrap.log"   # stdout: the publish token, once
bootstrap >"$SECRETS/bootstrap2.out" 2>"$LOGS/bootstrap2.log"
grep -q "created: nothing" "$LOGS/bootstrap2.log" || die "second bootstrap run created objects"
[[ ! -s $SECRETS/bootstrap2.out ]] || die "second bootstrap run printed a new token"
sed -n 's/^WEKNORA_EMBED_TOKEN=//p' "$SECRETS/bootstrap.out" >"$SECRETS/embed.token"
[[ -s $SECRETS/embed.token ]] || die "bootstrap printed no embed publish token"
# shellcheck source=/dev/null  # generated: WEKNORA_KB_ID, WEKNORA_AGENT_ID, WEKNORA_EMBED_* ids
. "$WORK/weknora.env"
grep -E "INFO legalbot.bootstrap: (created|model|embed)" "$LOGS/bootstrap.log" | sed -E 's/^INFO legalbot\.bootstrap: //'

log "5/9 Create KB-scoped keys: ingest+retrieve (ingest) and chat+retrieve (BFF apikey mode, 1 day)"
python3 - "$WEKNORA_URL" "$SECRETS" "$WEKNORA_KB_ID" <<'PY'
import json, sys, time, urllib.request

base, out, kb = sys.argv[1:4]
jwt, tenant = (open(f"{out}/{name}", encoding="utf-8").read() for name in ("login.jwt", "tenant"))
for name, capabilities in {"ingest": ["ingest", "retrieve"], "chat": ["chat", "retrieve"]}.items():
    body = {"name": f"legalbot-{name}", "full_access": False, "knowledge_base_ids": [kb],
            "capabilities": capabilities, "expires_at_unix": int(time.time()) + 86400}
    request = urllib.request.Request(
        f"{base}/api/v1/tenants/{tenant}/api-keys", json.dumps(body).encode(),
        {"Content-Type": "application/json", "Authorization": f"Bearer {jwt}"})
    with urllib.request.urlopen(request, timeout=30) as response:
        token = json.load(response)["data"]["token"]
    with open(f"{out}/{name}.key", "w", encoding="utf-8") as fh:
        fh.write(token)
PY

log "6/9 Build the site with site_url=$SITE_URL into $SITE_DIR, then the anchor map"
sed -E -e "s#^site_url = .*#site_url = \"$SITE_URL\"#" -e "s#^site_dir = .*#site_dir = \"$(basename "$SITE_DIR")\"#" \
  docs-site/zensical.toml >"$CONFIG"
grep -q "^site_url = \"$SITE_URL\"" "$CONFIG"
(cd docs-site && uv run --quiet zensical build --clean --strict -f "$(basename "$CONFIG")") >"$LOGS/zensical.log" 2>&1
uv run --quiet python -m legalbot.anchors --docs docs-site/docs --site "$SITE_DIR" --config "$CONFIG" \
  --out "$WORK/anchor_map.json"

log "7/9 Ingest into WeKnora (real parsing, chunking and embedding) -> $WORK/anchor_store.json"
WEKNORA_BASE_URL="$WEKNORA_URL" WEKNORA_INGEST_KEY="$(<"$SECRETS/ingest.key")" \
  uv run --quiet python -m legalbot.ingest --anchor-map "$WORK/anchor_map.json" \
  --store "$WORK/anchor_store.json" --kb "$WEKNORA_KB_ID" --docs docs-site/docs --poll-timeout 300 \
  >"$LOGS/ingest.log" 2>&1
grep -E "uploaded=|WARNING|ERROR" "$LOGS/ingest.log" | sed -E 's/^[A-Z]+ legalbot\.ingest: //'

log "8/9 Start the BFF in apikey mode (:$BFF_PORT) and embed mode (:$EMBED_BFF_PORT), docs on :$DOCS_PORT"
random_secret 24 >"$SECRETS/server.key"
bff() {  # bff NAME PORT MODE VAR=VALUE... : one BFF instance (exported, so no secret in argv)
  local name=$1 port=$2 mode=$3; shift 3
  (
    export UPSTREAM_MODE="$mode" WEKNORA_BASE_URL="$WEKNORA_URL" ANCHOR_STORE="$WORK/anchor_store.json" \
      DOCS_SITE_URL="$SITE_URL" BFF_SECRET BFF_SERVER_KEYS ALLOWED_ORIGINS="$ORIGIN" \
      RATE_PER_MIN=30 RATE_PER_DAY=500 GLOBAL_DAILY_TURNS=1000 LOG_LEVEL=INFO
    for assignment in "$@"; do export "${assignment?}"; done
    BFF_SECRET="$(random_secret 32)" BFF_SERVER_KEYS="$(<"$SECRETS/server.key")"
    exec uv run --quiet uvicorn legalbot.bff.app:app --host 127.0.0.1 --port "$port" \
      --no-server-header --no-proxy-headers  # client IPs come from TRUSTED_PROXIES, never uvicorn
  ) >"$LOGS/$name.log" 2>&1 &
  PIDS+=("$!")
}
bff bff_apikey "$BFF_PORT" apikey WEKNORA_API_KEY="$(<"$SECRETS/chat.key")" \
  WEKNORA_AGENT_ID="$WEKNORA_AGENT_ID" WEKNORA_KB_ID="$WEKNORA_KB_ID"
bff bff_embed "$EMBED_BFF_PORT" embed WEKNORA_EMBED_CHANNEL_ID="$WEKNORA_EMBED_CHANNEL_ID" \
  WEKNORA_EMBED_TOKEN="$(<"$SECRETS/embed.token")" WEKNORA_EMBED_ORIGIN="$WEKNORA_EMBED_ORIGIN"
start docs python3 scripts/serve_static.py "$DOCS_PORT" --bind 127.0.0.1 --directory "$SITE_DIR"
wait_http "http://127.0.0.1:$BFF_PORT/healthz"
wait_http "http://127.0.0.1:$EMBED_BFF_PORT/healthz"
wait_http "http://127.0.0.1:$DOCS_PORT/contracts/msa/"

log "9/9 Ask chained questions in both modes; verify answers, citations and deep links"
ask() {  # ask PORT OUT_FILE QUESTION [CONVERSATION_TOKEN]
  python3 -c 'import json,sys; print(json.dumps({"message": sys.argv[1], "conversation": sys.argv[2] or None}))' \
    "$3" "${4:-}" >"$WORK/request.json"
  curl -sS -N --fail-with-body --max-time 120 -X POST "http://127.0.0.1:$1/api/chat" \
    -H "Origin: $ORIGIN" -H "Content-Type: application/json" --data-binary "@$WORK/request.json" -o "$2"
  uv run --quiet python scripts/check_stream.py sse "$2" --site-url "$SITE_URL" --site-dir "$SITE_DIR"
}
conversation_of() {
  python3 - "$1" <<'PY'
import json, sys
for block in open(sys.argv[1], encoding="utf-8").read().split("\n\n"):
    if block.startswith("event: meta\n"):
        print(json.loads(block.split("data: ", 1)[1])["conversation"])
        break
PY
}
for mode in apikey embed; do
  port=$BFF_PORT && [[ $mode == embed ]] && port=$EMBED_BFF_PORT
  echo "-- $mode mode"
  ask "$port" "$WORK/$mode-1.sse" "$QUESTION"
  ask "$port" "$WORK/$mode-2.sse" "$FOLLOW_UP" "$(conversation_of "$WORK/$mode-1.sse")"
done
curl -sS --fail-with-body --max-time 120 -X POST "http://127.0.0.1:$BFF_PORT/v1/chat/completions" \
  -H "Authorization: Bearer $(<"$SECRETS/server.key")" -H "Content-Type: application/json" \
  -H "X-Conversation: live-demo" -o "$WORK/openai.json" \
  --data '{"model":"legalbot","messages":[{"role":"user","content":"Which law governs the Data Processing Agreement?"}]}'
uv run --quiet python scripts/check_stream.py openai "$WORK/openai.json" --site-url "$SITE_URL" --site-dir "$SITE_DIR"

python3 - "$WORK/apikey-1.sse" <<'PY'
import json, sys
done = [b for b in open(sys.argv[1], encoding="utf-8").read().split("\n\n") if b.startswith("event: done\n")][0]
data = json.loads(done.split("data: ", 1)[1])
print("\n" + data["answer"] + "\n")
for c in data["citations"]:
    print(f"  [{c['n']}] {c['url']}  ({c['section_title']})")
PY

log "Live demo passed (WeKnora Lite $(basename "$LITE_DIR"))"
if [[ ${DEMO_KEEP_RUNNING:-0} == 1 ]]; then
  cat <<EOF

Servers are up (Ctrl-C to stop and delete the throwaway secrets):
  docs site + widget   http://localhost:$DOCS_PORT/
  BFF (apikey mode)    http://localhost:$BFF_PORT/api/config
  BFF (embed mode)     http://localhost:$EMBED_BFF_PORT/api/config
  WeKnora Lite         $WEKNORA_URL  (data: $WORK/lite-data)
EOF
  wait
fi
