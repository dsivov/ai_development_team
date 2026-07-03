#!/bin/bash
# Optional: onboard the AI Development Team into its Context Graph workspace.
# Installs the tailored preset (ontology, rules, actions, RBAC, lifecycle, roles)
# and backfills the repo's real history (modules, author, commits, docs, code).
#
# Requires a running server (./scripts/cg_setup.sh first).
# Usage: ./scripts/cg_onboard.sh
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
CONFIG="$REPO_ROOT/cg/config.json"

read_cfg() { python3 -c "import json,sys;print(json.load(open('$CONFIG')).get('$1',''))"; }

CG_REPO="$(read_cfg context_graph_repo)"
URL="$(read_cfg server_url)";      [ -z "$URL" ] && URL="http://localhost:9621"
WS="$(read_cfg workspace)";        [ -z "$WS" ] && WS="ai_dev_team"
PRESET="$(read_cfg preset_dir)";   [ -z "$PRESET" ] && PRESET="cg/preset"
case "$CG_REPO" in /*) : ;; *) CG_REPO="$REPO_ROOT/$CG_REPO" ;; esac
case "$PRESET"  in /*) : ;; *) PRESET="$REPO_ROOT/$PRESET"  ;; esac

if ! curl -s -o /dev/null -w '%{http_code}' --max-time 3 "$URL/health" 2>/dev/null | grep -q 200; then
  echo "✗ No healthy server at $URL — run ./scripts/cg_setup.sh first."; exit 1
fi

PY="$CG_REPO/.venv/bin/python"; [ -x "$PY" ] || PY="python3"

echo "== 1/2 Installing the ai_dev_team preset into workspace '$WS' =="
"$PY" "$CG_REPO/presets/install.py" --preset "$PRESET" --workspace "$WS" --url "$URL"

echo
echo "== 2/2 Backfilling the repo (structure + docs + code) =="
"$PY" "$CG_REPO/presets/backfill_git.py" --repo "$REPO_ROOT" --workspace "$WS" --url "$URL" --code

cat <<EOF

Done. Workspace '$WS' is onboarded.
  • Read the live playbook:  curl -s $URL/workspace/playbook -H "LIGHTRAG-WORKSPACE: $WS"
  • Wire MCP:                cp cg/.mcp.json.example .mcp.json
  • Flip the switch:         set cg/config.json → "enabled": true
EOF
