#!/usr/bin/env bash
# The chatbot over the legoleze law texts: model stand-ins (or the configured endpoints),
# WeKnora Lite, bootstrap, anchor map, ingest, BFF and the built site with the chat window.
# Everything listens on 127.0.0.1. The site build is only read.
#
#   scripts/demo_legoleze.sh --build DIR            # everything; Ctrl-C stops it
#   scripts/demo_legoleze.sh --steps start          # single steps, left running:
#   scripts/demo_legoleze.sh --steps ingest,serve --build DIR
#   scripts/demo_legoleze.sh --steps stop
#
# Variables and what each step needs: README.md. Model endpoints: MODELS.md.
set -euo pipefail

die() { echo "error: $*" >&2; exit 1; }
log() { printf '==> %s\n' "$*"; }
usage="usage: $0 [--steps start,ingest,serve,stop] [--build DIR] [--corpus FILE] [--data DIR] [--weknora-lite BIN]"

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STEPS=""
BUILD="${LEGOLEZE_BUILD:-}"
CORPUS="${CORPUS:-$ROOT/corpus/legoleze-200.tsv}"
DATA="${DATA_DIR:-$ROOT/build/legoleze}"
LITE_BIN="${WEKNORA_LITE_BIN:-}"
while (($#)); do
  (($# >= 2)) || die "$usage"
  case $1 in
    --steps) STEPS=$2 ;;
    --build) BUILD=$2 ;;
    --corpus) CORPUS=$2 ;;
    --data) DATA=$2 ;;
    --weknora-lite) LITE_BIN=$2 ;;
    *) die "$usage" ;;
  esac
  shift 2
done

IFS=, read -ra RUN <<<"${STEPS:-start,ingest,serve}"
for step in "${RUN[@]}"; do
  [[ $step == @(start|ingest|serve|stop) ]] || die "unknown step '$step'; $usage"
done

umask 077
BUILD="${BUILD:+$(realpath -m -- "$BUILD")}"
CORPUS="$(realpath -m -- "$CORPUS")"
DATA="$(realpath -m -- "$DATA")"
LITE_BIN="${LITE_BIN:+$(realpath -m -- "$LITE_BIN")}"
CHAT_UI_DIST="$(realpath -m -- "${CHAT_UI_DIST:-$ROOT/ui/dist}")"

readonly SITE_PORT="${SITE_PORT:-8000}" WEKNORA_PORT="${WEKNORA_PORT:-8080}"
readonly MODEL_PORT="${MODEL_PORT:-8090}" BFF_PORT="${BFF_PORT:-8787}"
readonly CHAT_STANDIN="${CHAT_STANDIN:-fake}"
readonly SITE_URL="http://127.0.0.1:$SITE_PORT/" ORIGIN="http://127.0.0.1:$SITE_PORT"
readonly WEKNORA_URL="http://127.0.0.1:$WEKNORA_PORT" BFF_ORIGIN="http://127.0.0.1:$BFF_PORT"
readonly LOGS="$DATA/logs" SECRETS="$DATA/secrets" UNITS="$DATA/units"
PREFIX="legalbot-$(printf '%s' "$DATA" | cksum | cut -d' ' -f1)"
readonly PREFIX
readonly LIMITS=(--slice=app-t3code-agents.slice -p MemoryHigh=5G -p MemoryMax=6G -p MemorySwapMax=1G)
STARTED=()

mkdir -p "$LOGS" "$SECRETS" "$DATA/lite-data/files"
cd "$ROOT"

scoped() { systemd-run --user --scope --quiet --collect "${LIMITS[@]}" -- "$@"; }
py() { scoped uv run --quiet python "$@"; }

launch() { # launch NAME CMD... : detached in its own scope, recorded so that `stop` finds it
  local name=$1 unit="$PREFIX-$1.scope"
  shift
  ! systemctl --user is-active --quiet "$unit" || die "$name is already running; run --steps stop first"
  setsid systemd-run --user --scope --quiet --collect --unit="$unit" "${LIMITS[@]}" -- "$@" \
    </dev/null >"$LOGS/$name.log" 2>&1 &
  STARTED+=("$unit")
  echo "$unit" >>"$UNITS"
}

stop_units() {
  local unit
  for unit in "$@"; do systemctl --user stop "$unit" 2>/dev/null || true; done
}

cleanup() {
  local status=$?
  if [[ $status -ne 0 || -z $STEPS ]] && ((${#STARTED[@]})); then
    log "Stopping what this run started (logs: $LOGS)"
    stop_units "${STARTED[@]}"
  fi
}
trap cleanup EXIT
trap 'exit 130' INT TERM

require_free_port() {
  ! (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null || die "port $1 is already in use"
}

wait_http() { # wait_http URL NAME [SECONDS]
  for _ in $(seq 1 $((${3:-60} * 2))); do
    curl -fsS -o /dev/null "$1" 2>/dev/null && return 0
    sleep 0.5
  done
  die "$2 did not answer; see $LOGS/$2.log"
}

secret() { # secret NAME BYTES : hex, generated once per data folder
  [[ -s $SECRETS/$1 ]] || py -c 'import secrets, sys; print(secrets.token_hex(int(sys.argv[1])))' "$2" >"$SECRETS/$1"
  cat "$SECRETS/$1"
}

need_build() {
  [[ -n $BUILD && -f $BUILD/site/search.json ]] \
    || die "set --build or LEGOLEZE_BUILD to a legoleze web/build folder with site/search.json"
}

load_ids() {
  [[ -f $DATA/weknora.env ]] || die "no $DATA/weknora.env: run --steps start first"
  # shellcheck source=/dev/null
  . "$DATA/weknora.env"
}

standin_needed() {
  [[ -z ${LLM_BASE_URL:-}${LLM_MODEL:-} || -z ${EMBED_BASE_URL:-}${EMBED_MODEL:-} \
    || -z ${RERANK_BASE_URL:-}${RERANK_MODEL:-} ]]
}

model_hosts() { # WeKnora refuses private model hosts that are not whitelisted
  local url host list=127.0.0.1,localhost
  for url in "${LLM_BASE_URL:-}" "${EMBED_BASE_URL:-}" "${RERANK_BASE_URL:-}"; do
    host=${url#*://}
    host=${host%%/*}
    host=${host%:*}
    [[ -z $host ]] || list+=",$host"
  done
  echo "$list"
}

step_start() {
  [[ -x $LITE_BIN ]] || die "set --weknora-lite or WEKNORA_LITE_BIN to the WeKnora Lite binary"
  local lite_dir
  lite_dir="$(dirname "$LITE_BIN")"
  [[ -d $lite_dir/config && -d $lite_dir/migrations/sqlite ]] \
    || die "$lite_dir needs config/ and migrations/sqlite/ next to the binary"
  # WeKnora reads both from its working folder and may write there
  mkdir -p "$DATA/weknora"
  ln -sfn "$lite_dir/config" "$DATA/weknora/config"
  ln -sfn "$lite_dir/migrations" "$DATA/weknora/migrations"
  require_free_port "$WEKNORA_PORT"
  secret jwt 32 >/dev/null && secret aes 16 >/dev/null && secret signing 32 >/dev/null

  if standin_needed; then
    require_free_port "$MODEL_PORT"
    case $CHAT_STANDIN in
      fake) launch models uv run --quiet python -m legalbot.mock.fake_llm --host 127.0.0.1 --port "$MODEL_PORT" ;;
      claude)
        log "WARNING: Claude stand-in on 127.0.0.1:$MODEL_PORT, no authentication; never expose it"
        launch models uv run --quiet python scripts/claude_llm.py "$MODEL_PORT"
        ;;
      *) die "CHAT_STANDIN must be fake or claude" ;;
    esac
    wait_http "http://127.0.0.1:$MODEL_PORT/health" models
  fi

  log "WeKnora Lite on $WEKNORA_URL"
  # WeKnora knows no Danish locale; an unknown value goes into its prompts as written.
  EDITION=lite DB_DRIVER=sqlite DB_PATH="$DATA/lite-data/weknora.db" RETRIEVE_DRIVER=sqlite \
    STREAM_MANAGER_TYPE=memory STORAGE_TYPE=local LOCAL_STORAGE_BASE_DIR="$DATA/lite-data/files" \
    SERVER_HOST=127.0.0.1 SERVER_PORT="$WEKNORA_PORT" GIN_MODE=release LOG_LEVEL=info ENV_FILE=/dev/null \
    WEKNORA_LANGUAGE=Danish JWT_SECRET="$(secret jwt 32)" SYSTEM_AES_KEY="$(secret aes 16)" \
    SYSTEM_SIGNING_KEY="$(secret signing 32)" SSRF_WHITELIST="$(model_hosts)" \
    launch weknora env -C "$DATA/weknora" "$LITE_BIN"
  wait_http "$WEKNORA_URL/health" weknora 180

  log "Admin account and bootstrap key"
  secret password 16 >/dev/null # WeKnora takes 8-32 characters
  py - "$WEKNORA_URL" "$SECRETS" <<'PY'
import json, sys, urllib.error, urllib.request

base, out = sys.argv[1:3]

def call(path, body, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(base + path, json.dumps(body).encode(), headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)

password = open(f"{out}/password", encoding="utf-8").read().strip()
account = {"username": "admin", "email": "admin@example.com", "password": password}
credentials = {"email": account["email"], "password": password}
try:
    login = call("/api/v1/auth/login", credentials)
except urllib.error.HTTPError:
    call("/api/v1/auth/register", account)
    login = call("/api/v1/auth/login", credentials)
tenant = login["active_tenant"]["id"]
key = call(f"/api/v1/tenants/{tenant}/api-keys", {"name": "bootstrap", "full_access": True}, login["token"])
# data.api_key is the encrypted form and is rejected; data.token is the usable key.
for name, value in {"login.jwt": login["token"], "tenant": str(tenant), "admin.key": key["data"]["token"]}.items():
    with open(f"{out}/{name}", "w", encoding="utf-8") as fh:
        fh.write(value)
PY

  log "Bootstrap models, knowledge base and agent"
  # stdout carries the embed publish token, which apikey mode does not use
  WEKNORA_BASE_URL="$WEKNORA_URL" WEKNORA_ADMIN_KEY="$(<"$SECRETS/admin.key")" \
    MODEL_STANDIN_URL="http://127.0.0.1:$MODEL_PORT/v1" EMBED_ALLOWED_ORIGINS="$ORIGIN" \
    KB_NAME="${KB_NAME:-legoleze-law}" KB_LANGUAGES="${KB_LANGUAGES:-da}" \
    py -m legalbot.bootstrap --env-out "$DATA/weknora.env" >/dev/null
  load_ids

  log "Keys scoped to the knowledge base (7 days)"
  py - "$WEKNORA_URL" "$SECRETS" "$WEKNORA_KB_ID" <<'PY'
import json, sys, time, urllib.request

base, out, kb = sys.argv[1:4]
jwt, tenant = (open(f"{out}/{name}", encoding="utf-8").read() for name in ("login.jwt", "tenant"))
for name, capabilities in {"ingest": ["ingest", "retrieve"], "chat": ["chat", "retrieve"]}.items():
    body = {"name": f"legalbot-{name}", "full_access": False, "knowledge_base_ids": [kb],
            "capabilities": capabilities, "expires_at_unix": int(time.time()) + 7 * 86400}
    request = urllib.request.Request(
        f"{base}/api/v1/tenants/{tenant}/api-keys", json.dumps(body).encode(),
        {"Content-Type": "application/json", "Authorization": f"Bearer {jwt}"})
    with urllib.request.urlopen(request, timeout=30) as response:
        token = json.load(response)["data"]["token"]
    with open(f"{out}/{name}.key", "w", encoding="utf-8") as fh:
        fh.write(token)
PY
}

step_ingest() {
  need_build
  [[ -f $CORPUS ]] || die "corpus list $CORPUS not found"
  load_ids
  log "Anchor map for $(basename "$CORPUS")"
  py -m legalbot.legoleze --build "$BUILD" --corpus "$CORPUS" --site-url "$SITE_URL" --out "$DATA/anchor_map.json"
  log "Ingest (restart a running BFF afterwards: it reads the store at start)"
  WEKNORA_BASE_URL="$WEKNORA_URL" WEKNORA_INGEST_KEY="$(<"$SECRETS/ingest.key")" \
    py -m legalbot.ingest --anchor-map "$DATA/anchor_map.json" --store "$DATA/anchor_store.json" \
    --kb "$WEKNORA_KB_ID" --poll-timeout "${INGEST_TIMEOUT_S:-3600}"
}

step_serve() {
  need_build
  load_ids
  [[ -f $DATA/anchor_store.json ]] || die "no anchor store: run --steps ingest first"
  [[ -f $CHAT_UI_DIST/legalbot.js ]] \
    || die "no built chat window in $CHAT_UI_DIST: run npm ci && npm run build in chatbot/ui"
  require_free_port "$SITE_PORT"
  require_free_port "$BFF_PORT"
  secret bff 32 >/dev/null

  local csp="$DATA/csp-$BFF_PORT.caddy"
  if [[ ! -s $csp || $BUILD/site/search.json -nt $csp ]]; then
    log "Hashing the site's inline scripts for the CSP (minutes for the full site)"
    py scripts/csp_header.py --site "$BUILD/site" --out "$csp" --connect-src "$BFF_ORIGIN"
  fi

  launch site uv run --quiet python scripts/serve_static.py "$SITE_PORT" --bind 127.0.0.1 \
    --directory "$BUILD/site" --csp "$csp" \
    --chat-tag "<script src=\"$BFF_ORIGIN/chat/legalbot.js\" defer></script>"

  UPSTREAM_MODE=apikey WEKNORA_BASE_URL="$WEKNORA_URL" WEKNORA_API_KEY="$(<"$SECRETS/chat.key")" \
    WEKNORA_AGENT_ID="$WEKNORA_AGENT_ID" WEKNORA_KB_ID="$WEKNORA_KB_ID" \
    ANCHOR_STORE="$DATA/anchor_store.json" DOCS_SITE_URL="$SITE_URL" ALLOWED_ORIGINS="$ORIGIN,$BFF_ORIGIN" \
    CHAT_UI_DIST="$CHAT_UI_DIST" BFF_SECRET="$(secret bff 32)" RATE_PER_MIN="${RATE_PER_MIN:-30}" RATE_PER_DAY="${RATE_PER_DAY:-500}" \
    MAX_STREAMS_PER_IP="${MAX_STREAMS_PER_IP:-4}" \
    launch bff uv run --quiet uvicorn legalbot.chat_ui:app --host 127.0.0.1 --port "$BFF_PORT" \
    --no-server-header --no-proxy-headers

  wait_http "${SITE_URL}search.json" site
  wait_http "$BFF_ORIGIN/chat/legalbot.js" bff
  log "Site: $SITE_URL   BFF: $BFF_ORIGIN"
}

step_stop() {
  [[ -f $UNITS ]] || return 0
  local units
  mapfile -t units <"$UNITS"
  stop_units "${units[@]}"
  rm -f "$UNITS"
  STARTED=()
  log "Stopped"
}

[[ ${RUN[*]} == stop ]] || scoped uv sync --quiet
for step in "${RUN[@]}"; do "step_$step"; done

if [[ -z $STEPS ]]; then
  log "Running; Ctrl-C stops everything"
  while sleep 5; do
    for unit in "${STARTED[@]}"; do
      systemctl --user is-active --quiet "$unit" || die "$unit stopped; see $LOGS"
    done
  done
fi
