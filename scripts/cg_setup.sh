#!/bin/bash
# Optional: stand up a Context Graph server for the AI Development Team.
# Locates (or clones) the Context Graph repo, checks its config, and starts
# lightrag-server on the configured port. Idempotent — a healthy server is left as is.
#
# Usage: ./scripts/cg_setup.sh
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
CONFIG="$REPO_ROOT/cg/config.json"

read_cfg() { python3 -c "import json,sys;print(json.load(open('$CONFIG')).get('$1',''))"; }

CG_REPO="$(read_cfg context_graph_repo)"
URL="$(read_cfg server_url)"
[ -z "$URL" ] && URL="http://localhost:9621"

# Resolve the CG repo path relative to this repo if it isn't absolute.
case "$CG_REPO" in
  /*) : ;;
  *)  CG_REPO="$REPO_ROOT/$CG_REPO" ;;
esac

echo "Context Graph repo : $CG_REPO"
echo "Server URL         : $URL"
echo

# 1) Already healthy? Nothing to do.
if curl -s -o /dev/null -w '%{http_code}' --max-time 3 "$URL/health" 2>/dev/null | grep -q 200; then
  echo "✓ A Context Graph server is already healthy at $URL"
  exit 0
fi

# 2) Locate or clone the repo.
if [ ! -d "$CG_REPO/.git" ]; then
  echo "Context Graph not found at $CG_REPO — cloning…"
  git clone https://github.com/dsivov/Context_Graph.git "$CG_REPO"
fi

# 3) Sanity-check its environment.
if [ ! -f "$CG_REPO/.env" ]; then
  cat <<EOF
⚠  $CG_REPO/.env is missing. Context Graph needs LLM + embedding credentials and
   USE_CONTEXT_GRAPH=true. Copy $CG_REPO/env.example (or .env.example) to .env and fill it in,
   then re-run this script. See docs/CONTEXT_GRAPH.md.
EOF
  exit 1
fi

# 4) Start the server (prefer the repo's venv, else PATH).
echo "Starting lightrag-server…"
if [ -x "$CG_REPO/.venv/bin/lightrag-server" ]; then
  SERVER="$CG_REPO/.venv/bin/lightrag-server"
else
  SERVER="lightrag-server"
fi
( cd "$CG_REPO" && nohup "$SERVER" --host 0.0.0.0 --port 9621 > "$REPO_ROOT/cg/server.out" 2>&1 & )

# 5) Wait for health.
echo -n "Waiting for health"
for _ in $(seq 1 60); do
  if curl -s -o /dev/null -w '%{http_code}' --max-time 2 "$URL/health" 2>/dev/null | grep -q 200; then
    echo " ✓"
    echo "Context Graph is up at $URL. Next: ./scripts/cg_onboard.sh"
    exit 0
  fi
  echo -n "."; sleep 1
done
echo
echo "✗ Server did not become healthy — see cg/server.out"
exit 1
