#!/bin/sh
# check-env.sh - Validate the developer environment before starting a session
#
# Usage: ./mddocs/scripts/check-env.sh
#
# Required env vars are read from .env-required (one per line, blank lines and
# # comments ignored). If .env-required does not exist, only tool checks run.
#
# Example .env-required:
#   # Git credentials
#   GIT_HOST
#   GIT_TOKEN
#   # Project identifier
#   MY_PROJECT_ID
#
# Tool checks (always run): mdbook, jq, python3
#
# Exit codes:
#   0  All checks pass
#   1  One or more checks failed

set -u

failures=0

check() {
  label="$1"
  result="$2"
  if [ "$result" = "ok" ]; then
    printf "  [ok] %s\n" "$label"
  else
    printf "  [FAIL] %s - %s\n" "$label" "$result"
    failures=$((failures + 1))
  fi
}

echo "==> check-env: validating developer environment"

# --- Required env vars (configurable) ---
ENV_REQUIRED_FILE=".env-required"

if [ -f "$ENV_REQUIRED_FILE" ]; then
  echo ""
  echo "-- env vars ($ENV_REQUIRED_FILE) --"
  while IFS= read -r line; do
    # strip comments and blank lines
    line=$(echo "$line" | sed 's/#.*//' | tr -d '[:space:]')
    [ -z "$line" ] && continue
    eval "val=\${${line}:-}"
    if [ -n "$val" ]; then
      check "$line" "ok"
    else
      check "$line" "not set"
    fi
  done < "$ENV_REQUIRED_FILE"
else
  echo ""
  echo "-- env vars: no .env-required found; skipping (see session-open-checklist.md) --"
fi

# --- Tool checks (always run) ---
echo ""
echo "-- tools --"

if command -v mdbook >/dev/null 2>&1; then
  check "mdbook" "ok"
else
  check "mdbook" "not found - install with: cargo install mdbook"
fi

if command -v jq >/dev/null 2>&1; then
  check "jq" "ok"
else
  check "jq" "not found - install with: brew install jq"
fi

if command -v python3 >/dev/null 2>&1; then
  check "python3" "ok"
else
  check "python3" "not found - required for sync-agents.sh"
fi

if command -v uv >/dev/null 2>&1; then
  check "uv" "ok"
else
  check "uv" "not found - install with: curl -LsSf https://astral.sh/uv/install.sh | sh"
fi

# --- Python virtualenv / dependencies ---
echo ""
echo "-- python env --"

if [ -f "requirements.txt" ]; then
  check "requirements.txt" "ok"
else
  check "requirements.txt" "not found - run ./mddocs/scripts/setup/python-env.sh --freeze (or re-adopt) to pin harness deps"
fi

if [ -d ".venv" ]; then
  check ".venv" "ok"
else
  check ".venv" "not found - run ./mddocs/scripts/setup/python-env.sh"
fi

if [ -x ".venv/bin/python" ]; then
  if ".venv/bin/python" -c "import mcp, yaml, fastmcp" >/dev/null 2>&1; then
    check "python deps (mcp, yaml, fastmcp)" "ok"
  else
    check "python deps (mcp, yaml, fastmcp)" "missing modules - run ./mddocs/scripts/setup/python-env.sh --install"
  fi
else
  check "python deps (mcp, yaml, fastmcp)" ".venv/bin/python not found - run ./mddocs/scripts/setup/python-env.sh"
fi

# --- MCP server checks (manifest-driven + per-runtime wiring) ---
echo ""
echo "-- mcp servers --"

# 1. Single source of truth (mcp/manifest.json)
if [ -f "mcp/manifest.json" ]; then
  check "mcp/manifest.json (MCP registry, single source of truth)" "ok"
else
  check "mcp/manifest.json (MCP registry, single source of truth)" "not found - MCP single source of truth missing"
fi

# 2. Every server entry point exists (from the manifest)
if command -v jq >/dev/null 2>&1 && [ -f "mcp/manifest.json" ]; then
  missing_scripts=""
  while IFS= read -r p; do
    [ -z "$p" ] && continue
    if [ ! -f "$p" ]; then
      missing_scripts="$missing_scripts $p"
    fi
  done <<EOF
$(jq -r '.servers[]?.entrypoint? // empty' mcp/manifest.json 2>/dev/null | sort -u)
EOF
  if [ -z "$missing_scripts" ]; then
    check "MCP server entry points (mcp/manifest.json)" "ok"
  else
    check "MCP server entry points (mcp/manifest.json)" "missing:$missing_scripts - ensure server files are present"
  fi
fi

# 3. OpenCode wiring (opencode.json) matches the manifest - no drift
if command -v python3 >/dev/null 2>&1 && [ -f "mcp/manifest.json" ] && [ -f "mcp/mcp-config.py" ]; then
  if python3 mcp/mcp-config.py --check-opencode opencode.json >/dev/null 2>&1; then
    check "opencode.json mcp wiring (matches mcp/manifest.json)" "ok"
  else
    check "opencode.json mcp wiring (matches mcp/manifest.json)" "drift - run mcp/mcp-config.py --check-opencode and fix opencode.json"
  fi
else
  check "opencode.json mcp wiring (matches mcp/manifest.json)" "skipped - python3, mcp/manifest.json, or mcp/mcp-config.py missing"
fi

# 4. Codex wiring (.codex/config.toml), if present - must match the manifest
#    and use workspace-relative paths (catches the v1.0.0 absolute-path failure)
if [ -f ".codex/config.toml" ]; then
  if command -v python3 >/dev/null 2>&1 && [ -f "mcp/mcp-config.py" ]; then
    if python3 mcp/mcp-config.py --check-codex .codex/config.toml >/dev/null 2>&1; then
      check ".codex/config.toml mcp wiring (matches mcp/manifest.json)" "ok"
    else
      check ".codex/config.toml mcp wiring (matches mcp/manifest.json)" "drift/absolute-path/explicit-cwd - regenerate with tool-adapter.sh --tool codex (workspace-relative, no explicit cwd)"
    fi
  else
    check ".codex/config.toml mcp wiring (matches mcp/manifest.json)" "skipped - python3 or mcp/mcp-config.py missing"
  fi
else
  printf "  [note] .codex/config.toml not present - Codex MCP not wired (run tool-adapter.sh --tool codex if you use Codex)\n"
fi

# --- Summary ---
echo ""
if [ "$failures" -eq 0 ]; then
  echo "==> All checks passed"
  exit 0
else
  echo "==> $failures check(s) failed - resolve before proceeding"
  exit 1
fi
