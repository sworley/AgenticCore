#!/usr/bin/env bash
# tool-adapter.sh - Generate/configure the agent-runtime adapter for an adopted
# AgenticCore project.
#
# The AgenticCore harness is TOOL-AGNOSTIC: roles, process gates, bench model,
# task queue, docs, and MCP servers are neutral. Each agent runtime (opencode,
# codex, ...) is a thin, regenerable ADAPTER generated from the canonical source
# in `.agents/` (agent bodies + `.agents/_meta.yaml` frontmatter) and the MCP
# servers in `mddocs/mcp/` / `mcp/`.
#
# This script is run INSIDE the adopted project root. It does not prescribe a
# tool: `--tool none` (default) leaves the tree as a bring-your-own baseline and
# only prints guidance. `--tool opencode` regenerates the opencode adapter.
# `--tool codex` writes a reference codex adapter.
#
# USAGE
#   tool-adapter.sh --tool <none|opencode|codex> [--profile <name>] [--dry-run]
#
# ARGUMENTS
#   --tool <none|opencode|codex>   Which adapter to generate/configure.
#                                  Default: none (BYO).
#   --profile <name>               Declarative behavior profile name
#                                  (profiles.yaml). Default: openai-medium.
#                                  Recorded into the generated start script as
#                                  AGENTICCORE_PROFILE for profile-aware tooling;
#                                  OpenCode/Codex do not consume it to select a
#                                  model/provider (configure those in the runtime
#                                  config).
#   --dry-run                      Report what would happen; write nothing.
#   -h, --help                     Show this help and exit.
#
# EXIT CODES
#   0  Success
#   1  Usage/argument error
#   2  Missing canonical source (.agents/) or generator
set -eu

TOOL="none"
PROFILE="openai-medium"
DRY_RUN=0

usage() {
  cat >&2 << 'EOF'
Usage: tool-adapter.sh [--tool none|opencode|codex] [--profile <name>] [--dry-run]

Generate/configure the agent-runtime adapter for an adopted AgenticCore project.
Run from the project root. The harness itself is tool-agnostic; this only emits
an optional adapter for a chosen runtime.

  --tool <none|opencode|codex>   Adapter to generate (default: none = bring your own)
  --profile <name>               Declarative behavior profile (default: openai-medium;
                                  recorded as AGENTICCORE_PROFILE; not a model selector)
  --dry-run                      Report what would happen; write nothing
  -h, --help                     Show this help and exit

Example:
  tool-adapter.sh --tool opencode --profile openai-reasoning   # regenerate opencode adapter
  tool-adapter.sh --tool codex                                 # write a reference .codex/ adapter
  tool-adapter.sh --tool none                                  # BYO baseline (default)

See mddocs/management/tooling/tooling-contract.md for the tool-neutral contract.
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --tool)   TOOL="$2"; shift 2 ;;
    --profile) PROFILE="$2"; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "ERROR: unknown argument: $1" >&2; usage; exit 1 ;;
  esac
done

case "$TOOL" in
  none|opencode|codex) ;;
  *) echo "ERROR: --tool must be one of: none opencode codex" >&2; usage; exit 1 ;;
esac

# --profile is a soft knob for KNOWN built-ins, but the value is interpolated
# into the generated launcher (sed) and exported to the runtime, so it must be a
# safe token. Reject anything that could inject into or break the generated
# script; an unknown-but-safe name still falls back to the resolver's default
# (WARN) so a newer profile name never hard-fails an older harness.
case "$PROFILE" in
  ''|*[!A-Za-z0-9_-]*)
    echo "ERROR: --profile '$PROFILE' is invalid - allowed characters: A-Z a-z 0-9 _ -" >&2
    exit 1
    ;;
esac
case "$PROFILE" in
  openai-fast|openai-medium|openai-reasoning|bedrock-claude) ;;
  *) echo "WARN: --profile '$PROFILE' is not a known built-in profile - defaults apply." >&2 ;;
esac

REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$REPO_ROOT"

log() { printf '%s\n' "$*"; }
warn() { printf 'WARN: %s\n' "$*" >&2; }
dry() {
  # Always returns 0 so a non-dry-run call never trips `set -e`.
  if [ "$DRY_RUN" -eq 1 ]; then
    printf '  [dry-run] %s\n' "$*"
  fi
  return 0
}

# strip_opencode_placeholder_models - remove the placeholder `model` key from
# each generated agent's frontmatter so opencode uses the user's configured
# default model (global config or `-m`) instead of an unresolvable 'provider/*'
# placeholder, which would stop the session cold.
strip_opencode_placeholder_models() {
  local f
  for f in "$REPO_ROOT"/.opencode/agents/*.md; do
    [ -f "$f" ] || continue
    python3 - "$f" << 'PY'
import sys
p = sys.argv[1]
lines = open(p).read().splitlines()
if len(lines) >= 2 and lines[0].strip() == '---':
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == '---':
            end = i
            break
    if end is not None:
        fm = [l for l in lines[1:end] if not l.startswith('model:')]
        open(p, 'w').write('\n'.join([lines[0]] + fm + lines[end:]) + '\n')
PY
  done
}

SYNC="$REPO_ROOT/.agents/sync-agents.sh"

case "$TOOL" in
  none)
    log "==> tool-adapter: --tool none (bring your own tool)"
    log ""
    log "The AgenticCore harness is tool-agnostic; no adapter was generated."
    log "The committed 'opencode.json' is a REFERENCE adapter - optional, and it may"
    log "be removed or replaced if you use a different runtime."
    log "The root AGENT.md and AGENTS.md instruction surfaces are always shipped and"
    log "kept synchronized regardless of the selected adapter."
    dry "would sync AGENTS.md from AGENT.md"
    if [ "$DRY_RUN" -ne 1 ] && [ -f "$REPO_ROOT/AGENT.md" ]; then
      cp "$REPO_ROOT/AGENT.md" "$REPO_ROOT/AGENTS.md"
      log "    synced $REPO_ROOT/AGENTS.md from AGENT.md"
    fi
    log ""
    log "To pick a runtime adapter at adoption time, re-run adopt.sh with --tool, or"
    log "generate one now:"
    log "  ./mddocs/scripts/setup/tool-adapter.sh --tool opencode   # start-opencode.sh + local config"
    log "  ./mddocs/scripts/setup/tool-adapter.sh --tool codex      # start-codex.sh + .codex/"
    log ""
    log "To connect any agent runtime, honor the Tooling Contract:"
    log "  mddocs/management/tooling/tooling-contract.md"
    ;;

  opencode)
    if [ ! -f "$REPO_ROOT/opencode.json" ]; then
      warn "opencode.json not found in $REPO_ROOT - the opencode adapter needs it."
      [ "$DRY_RUN" -eq 1 ] && { dry "would update opencode adapter"; exit 0; }
      exit 2
    fi
    if [ ! -x "$SYNC" ]; then
      warn "sync-agents.sh not found/executable at $SYNC - opencode agents not regenerated."
      [ "$DRY_RUN" -eq 1 ] && { dry "would regenerate .opencode/agents/"; exit 0; }
      exit 2
    fi
    log "==> tool-adapter: --tool opencode (generating the opencode adapter)"
    dry "would run: $SYNC"
    if [ "$DRY_RUN" -ne 1 ]; then
      bash "$SYNC"
      strip_opencode_placeholder_models
    fi
    dry "would write: $REPO_ROOT/start-opencode.sh"
    if [ "$DRY_RUN" -ne 1 ]; then
      cat > "$REPO_ROOT/start-opencode.sh" << 'EOF'
#!/usr/bin/env bash
# start-opencode.sh - launch opencode in this project with its local config.
# cd'ing here isolates the directory so opencode picks up ./opencode.json;
# your global ~/.config/opencode still applies (deep-merged).
#
# AGENTICCORE_PROFILE records the selected model-profile name (profiles.yaml) for
# profile-aware tooling. OpenCode does not consume it (or profiles.yaml behavior
# axes) to select a model/provider - configure the runtime model in opencode.json,
# opencode.json.local, or global OpenCode config. Override the recorded value with:
#   AGENTICCORE_PROFILE=<name> ./start-opencode.sh
set -euo pipefail
export AGENTICCORE_PROFILE="${AGENTICCORE_PROFILE:-@PROFILE@}"
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if ! command -v opencode >/dev/null 2>&1; then
  echo "opencode is not installed. AgenticCore ships the config/adapters but not the runtime." >&2
  echo "Install an AgenticCore-compatible runtime (see the README requirements table and" >&2
  echo "mddocs/management/tooling/tooling-contract.md), or run the harness with your own tool." >&2
  exit 1
fi
exec opencode "$@"
EOF
      sed -i "s/@PROFILE@/$PROFILE/" "$REPO_ROOT/start-opencode.sh"
      chmod +x "$REPO_ROOT/start-opencode.sh"
      log "    wrote $REPO_ROOT/start-opencode.sh (profile $PROFILE)"
    fi
    log "    opencode.json present: $(test -f "$REPO_ROOT/opencode.json" && echo yes || echo no)"
    log "    .opencode/agents/ regenerated from canonical .agents/"
    log ""
    log "opencode adapter ready. Open with:"
    log "  cd $REPO_ROOT"
    log "  ./start-opencode.sh      # (or: opencode)"
    log "  Say: \"Lead-engineer, session open\""
    ;;

  codex)
    CODEX_DIR="$REPO_ROOT/.codex"
    log "==> tool-adapter: --tool codex (writing a codex adapter reference)"
    if [ ! -x "$SYNC" ]; then
      warn "sync-agents.sh not found/executable at $SYNC - Codex agents and AGENTS.md not regenerated."
      [ "$DRY_RUN" -eq 1 ] && { dry "would regenerate .codex/agents/ and AGENTS.md"; exit 0; }
      exit 2
    fi
    dry "would run: $SYNC (regenerate .codex/agents + AGENTS.md from .agents/ + AGENT.md)"
    if [ "$DRY_RUN" -ne 1 ]; then
      bash "$SYNC"
    fi
    dry "would write $CODEX_DIR/README.md"
    if [ "$DRY_RUN" -ne 1 ]; then
      mkdir -p "$CODEX_DIR"
      cat > "$CODEX_DIR/README.md" << 'EOF'
# .codex - Codex CLI adapter (project-scoped config)

Codex CLI is a supported AgenticCore runtime adapter. This directory holds the
project-scoped Codex config generated by `tool-adapter.sh --tool codex`; it is the
portable, workspace-relative wiring for the framework MCP servers. It also carries
the Codex project-scoped agent surface.

## How Codex connects to the harness

- Codex reads the repo-root `AGENTS.md` as project instructions. `AGENTS.md` is
  generated as a full synchronized copy of `AGENT.md` (adopter root persona after
  export), not a pointer file. It carries the Lead-Engineer persona, command and
  delegation protocol, skill-first rule, and standing policy.
- The agent roster is materialized in `.codex/agents/*.toml` - Codex project-scoped
  custom agents (`name` / `description` / `developer_instructions`), rendered from
  `.agents/` by `sync-agents.sh`. This is the Codex analog of
  `.opencode/agents/`, and it is committed (like that dir). Regenerate with
  `.agents/sync-agents.sh` or `tool-adapter.sh --tool codex` after editing
  `.agents/<name>.md` or `_meta.yaml`.
- Codex subagents are spawned when the HIL asks directly, or when `AGENTS.md` or a
  skill instructs the lead to delegate. The generated `AGENTS.md` therefore names
  the specialist agents and requires delegation before task work; custom-agent
  descriptions alone do not trigger autonomous delegation.
- Skills are NOT mirrored into `.codex/`. Skills live in the shared, tool-neutral
  `.agents/skills/` surface (the Agent Skills standard), which current Codex reads
  directly from the repo root up. Add a skill under `.agents/skills/<name>/SKILL.md`;
  no per-tool adapter is needed. Verify `/skills` against the pinned Codex version.
- MCP servers are auto-wired in `config.toml` (generated from `mcp/manifest.json`),
  using workspace-relative paths with no explicit server `cwd`, so Codex uses the
  thread/project cwd and paths survive relocation.
- Codex custom agents inherit the parent session's sandbox and approval policy and
  cannot override per-agent permissions in TOML. Evaluator/orchestrator roles are
  instruction-only for Codex unless the HIL runs them in a separate read-only
  Codex session or wrapper. The HIL-only `approve_finding_update` grant is
  enforced in OpenCode; Codex must use restricted sessions/server-side controls
  where hard enforcement is required. See ADR-0053 and the Tooling Contract.

## Config.toml (project-scoped)

`config.toml` registers the framework MCP servers and enables bounded subagent
concurrency:

| Server | Required | Purpose |
|---|---|---|
| `rag-docs` | yes | BM25 search over `mddocs/` |
| `review-ledger-security` | yes | Security findings/review ledger (`SF`/`SR`) |
| `review-ledger-reviews` | yes | Review ledger (`RF`/`RR`) |

Codex loads project-scoped `.codex/config.toml` ONLY when the project is TRUSTED.
Run `codex` in this repo and trust the project when prompted (or set
`projects.<path>.trust_level = "trusted"` in `~/.codex/config.toml`). An untrusted
project skips project-scoped config, so these servers would NOT be registered.

## Regenerate

Apply changes to `mcp/manifest.json` or `.agents/` by re-running:

```sh
./mddocs/scripts/setup/tool-adapter.sh --tool codex
```

Honor the permission surface documented in `PROCESS.md` and
`mddocs/management/tooling/tooling-contract.md`. See the Tooling Contract for
the stable contract.
EOF
      log "    wrote $CODEX_DIR/README.md"
    fi
    dry "would write $CODEX_DIR/config.toml (from mcp/manifest.json)"
    if [ "$DRY_RUN" -ne 1 ]; then
      if python3 "$REPO_ROOT/mcp/mcp-config.py" --codex > "$CODEX_DIR/config.toml"; then
        log "    wrote $CODEX_DIR/config.toml"
      else
        warn "mcp-config.py failed to generate $CODEX_DIR/config.toml - check mcp/manifest.json"
      fi
    fi
    dry "would write: $REPO_ROOT/start-codex.sh"
    if [ "$DRY_RUN" -ne 1 ]; then
      cat > "$REPO_ROOT/start-codex.sh" << 'EOF'
#!/usr/bin/env bash
# start-codex.sh - launch codex in this project with its local context.
# cd'ing here isolates the directory so codex picks up the local config;
# your global codex config still applies.
#
# AGENTICCORE_PROFILE records the selected model-profile name (profiles.yaml) for
# profile-aware tooling. Codex does not consume it (or profiles.yaml behavior axes)
# to select a model/provider - configure the Codex model/provider in Codex config.
# Override the recorded value with: AGENTICCORE_PROFILE=<name> ./start-codex.sh
set -euo pipefail
export AGENTICCORE_PROFILE="${AGENTICCORE_PROFILE:-@PROFILE@}"
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if ! command -v codex >/dev/null 2>&1; then
  echo "codex is not installed. AgenticCore ships the config/adapters but not the runtime." >&2
  echo "Install an AgenticCore-compatible runtime (see the README requirements table and" >&2
  echo "mddocs/management/tooling/tooling-contract.md), or run the harness with your own tool." >&2
  exit 1
fi
exec codex "$@"
EOF
      sed -i "s/@PROFILE@/$PROFILE/" "$REPO_ROOT/start-codex.sh"
      chmod +x "$REPO_ROOT/start-codex.sh"
      log "    wrote $REPO_ROOT/start-codex.sh"
    fi
    log ""
    log "codex adapter ready. Open with:"
    log "  cd $REPO_ROOT"
    log "  ./start-codex.sh        # (or: codex)"
    log "  Say: \"Lead-engineer, session open\""
    log "  MCP servers wired in .codex/config.toml - trust the project so Codex loads it"
    log "  Verify with: codex mcp list"
    ;;
esac

exit 0
