#!/usr/bin/env bash
# adopt.sh - Single-command adopter onboarding wrapper.
#
# Orchestrates existing tooling only: export-framework.sh does the
# export/adoption logic (ADR-0015 D-1, D-5, D-7); this script reimplements none
# of the D-7 confidentiality controls (dirty-tree guard, remote severance,
# history scrub, target-identity guard). Every non-zero export-framework.sh
# exit aborts immediately with no further steps run.
#
# Stages (matching the script's log output):
#   Step 3  create the target directory (base name + .01 management-layer suffix)
#   Step 4  run export-framework.sh into the target
#   Step 5  provision the project-local Python env and build .envrc (python-env.sh)
#   Step 6  toolchain dependency check (toolchain.sh --check; optional install/skip)
#   Step 7  validate the exported target (check-env.sh + mdbook build)
#   Step 8  configure the tool adapter (tool-adapter.sh --tool/--profile)
#           (--regen also re-applies agents/models in place)
#   Step 9  provision the .00 HIL workspace (provision-bench.sh --pattern h)
#           after the repo/initial commit exists; add its bench-registry entry
# Steps 1-2 (clone/setup) and opening an agentic session remain manual.
#
# Run `adopt.sh --help` for the authoritative argument reference, defaults,
# and examples. usage() below is the single source of truth; do not duplicate
# the parameter list in this header.
#
# Exit codes: 0 success; 1 usage/argument or local precondition error; 2-7
# export-framework.sh exit codes surfaced verbatim; 8 post-export validation
# failed (the target was already created); tool-adapter/model-distribution
# failures after export are warnings (no dedicated exit code).
#
# See also:
#   mddocs/management/reference/adoption/bootstrap-new-project.md (full procedure)
#   mddocs/adr/adr-0015-framework-distribution-adoption-model.md (D-7)

set -euo pipefail

# ---------------------------------------------------------------------------
# Self-locate the framework repo root (ADR-0017 Convention 1). This script
# lives at mddocs/scripts/setup/adopt.sh, so the framework root is three
# levels up. pwd -P (physical) matches the convention used by
# export-framework.sh's own self-location so a symlinked invocation path
# still canonicalizes consistently.
# ---------------------------------------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
FRAMEWORK_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd -P)"
EXPORT_SCRIPT="$FRAMEWORK_ROOT/mddocs/scripts/export-framework.sh"

# ---------------------------------------------------------------------------
# Logging helpers (mirrors export-framework.sh's style)
# ---------------------------------------------------------------------------
log()  { printf '%s\n' "$*"; }
warn() { printf 'WARN: %s\n' "$*" >&2; }
err()  { printf 'ERROR: %s\n' "$*" >&2; }

dry_note() {
  if [ "$DRY_RUN" -eq 1 ]; then
    printf '  [dry-run] %s\n' "$*"
  fi
}

# ---------------------------------------------------------------------------
# Defaults / arg parsing
# ---------------------------------------------------------------------------
TARGET=""
SLUG=""
FLOW=""
DRY_RUN=0
FORCE=0
YES=0   # AP-085: -y/--yes skips the mkdir confirmation prompt
TOOL="none"   # tool-neutral default - adapter generated on demand (tool-adapter.sh)
TOOL_SET=0    # 1 when --tool was supplied explicitly (vs. prompt-default)
PROFILE="openai-medium"   # declarative model profile (profiles.yaml); see ADR for the 4-layer split
PROFILE_SET=0            # 1 when --profile was supplied explicitly
REGEN=0       # 1 when --regen: regenerate agents/models (skip export on existing tree)
MIGRATE_PROJECTS=""       # optional: prior harness root / projects dir to migrate (Flow A)
MIGRATE_SOURCE_DESC=""    # validated source shape, for confirmation display
MIGRATE_EXCLUDES=()       # optional repeatable source-relative globs to exclude from migration

usage() {
  cat >&2 << 'EOF'
Usage: adopt.sh [--target <dir>] [--slug <SLUG>] [--flow empty|rehome]
                [--tool none|opencode|codex] [--profile <name>]
                [--migrate-projects <dir>] [--migrate-exclude <glob>]...
                [--regen] [--dry-run] [--force] [-y|--yes]

Single-command adopter onboarding wrapper. Runs the post-clone stages:
create target, export-framework.sh, Python env + .envrc, toolchain check,
validation (check-env.sh + mdbook build), tool adapter configuration
(--tool/--profile), and .00 HIL workspace provisioning (Pattern H, locked);
--regen refreshes agents/models in place on an existing export. Cloning the
framework and opening an agentic session remain manual.

  --target <dir>          Target directory (the adopter's BASE project name).
                          Prompted interactively if omitted and stdin is a
                          TTY (following AP-074's convention:
                          <workdir>/<toolset>/<host>/<group>/<project>).
                          ALWAYS confirmed before mkdir -p (skippable with -y).
                          The `.01` management-layer suffix is ALWAYS appended:
                          `./my-project` -> `./my-project.01`, and
                          `./myproject.v0.01` -> `./myproject.v0.01.01`.
  --slug <SLUG>           Adopter project slug (non-empty uppercase ASCII;
                          prompted if omitted and stdin is a TTY)
  --flow empty|rehome     Pass-through to export-framework.sh
  --tool none|opencode|codex
                          Agent-runtime adapter to generate (default: none).
                          The harness core is tool-agnostic; adapters are
                          generated on demand. none = bring your own tool.
  --profile <name>        Declarative model profile name (default: openai-medium).
                          Built-in names: openai-fast | openai-medium |
                          openai-reasoning | bedrock-claude (see profiles.yaml).
                          Recorded as AGENTICCORE_PROFILE in the generated start
                          script and passed to tool-adapter.sh /
                          model-distribution.sh. This does not select the
                          OpenCode/Codex model or provider; configure the runtime
                          model separately (opencode.json, opencode.json.local,
                          global opencode config, or opencode run -m).
  --migrate-projects <dir>
                          Carry project contexts from a prior harness root
                          (mddocs/projects/ or projects/) or a projects/
                          directory into the new .01 target's mddocs/projects/
                          plane using preserve/raw import mode (ADR-0049):
                          byte-for-byte copy, advisory framework-doc findings,
                          secrets/credentials/CUI block, and migration
                          provenance recorded in mddocs/projects/
                          migration-manifest.yaml. Migration bootstraps the
                          target .venv via python-env.sh so PyYAML is
                          available; Step 5 reuses it. Flow A only; passed to
                          export-framework.sh. The source is validated before
                          any mutation and shown in the target confirmation for
                          acknowledgment; it is read-only. Cannot be combined
                          with --flow rehome or --regen (use the
                          ac-project-context-migration skill for existing
                          harnesses). Destination is implicit.
  --migrate-exclude <glob>
                          Repeatable. Exclude a source-relative path/glob from
                          the project migration (passed to migrate-projects.py
                          --exclude; e.g. 'acme/evidence/foo.yaml'). Paths are
                          relative to the source projects/ plane. Requires
                          --migrate-projects. This drops the path from the
                          import; it is not a false-positive waiver.
  --regen                 Force-regenerate the agent adapter and re-apply the
                          model distribution, refreshing the framework's
                          canonical agent source + setup scripts into the
                          target (preserving its .agents/model-profile.yaml).
                          On an existing framework export this skips the full
                          re-export and updates agents/models in place.
  --dry-run               Pass-through to export-framework.sh; also skips
                          every mutating step in this script - zero side
                          effects end to end
  --force                 Pass-through to export-framework.sh (scoped by
                          export-framework.sh to the Flow B dirty-tree
                          guard ONLY)
  -y, --yes               Skip the mkdir confirmation prompt (non-interactive
                          / scripted adoption)
  -h, --help              Show this help and exit

Examples:
  adopt.sh --target ~/dev/my-project --slug ACME --dry-run
  adopt.sh --target ~/dev/my-project --slug ACME
  adopt.sh --target ./my-project --slug ACME             # relative path OK (AP-084)
  adopt.sh --slug ACME                                    # prompted for --target
  adopt.sh --target ~/dev/my-project --slug ACME --yes    # no confirm
  adopt.sh --target ~/dev/existing-repo --slug ACME --flow rehome
  adopt.sh --target ~/dev/my-project --slug ACME --tool opencode   # generate opencode adapter
  adopt.sh --target ~/dev/my-project --slug ACME --tool codex      # generate codex adapter
  adopt.sh --target ~/dev/my-project --slug ACME --tool opencode --profile openai-reasoning
  adopt.sh --target ~/dev/my-project --slug ACME --migrate-projects ../prior-harness
  adopt.sh --target ~/dev/my-project --tool opencode --regen       # refresh agents/models in place
  # --target is the base name; .01 is appended -> <name>.01
  # Carrying existing project contexts from a prior harness? Add
  # --migrate-projects <prior-harness> during fresh adoption, or after adoption
  # ask your agent to run the ac-project-context-migration skill in the new
  # harness (see mddocs/scripts/migrate-projects.md).

This script orchestrates existing tooling only:
  export-framework.sh    - the export/adoption logic (ADR-0015 D-7)
  check-env.sh            - environment validation

Exit codes: 0 success; 1 usage/argument or local precondition error; 2-7
export-framework.sh exit codes surfaced verbatim; 8 post-export validation
failed; tool-adapter/model-distribution failures after export are warnings.
Every non-zero export-framework.sh exit aborts immediately with no further
steps run. See mddocs/adr/adr-0015-framework-distribution-adoption-model.md D-7.
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --target)               TARGET="$2"; shift 2 ;;
    --slug)                 SLUG="$2"; shift 2 ;;
    --flow)                 FLOW="$2"; shift 2 ;;
    --tool)                 TOOL="$2"; TOOL_SET=1; shift 2 ;;
    --profile)              PROFILE="$2"; PROFILE_SET=1; shift 2 ;;
    --migrate-projects)     MIGRATE_PROJECTS="$2"; shift 2 ;;
    --migrate-exclude)      MIGRATE_EXCLUDES+=("$2"); shift 2 ;;
    --regen)                 REGEN=1; shift ;;
    --dry-run)               DRY_RUN=1; shift ;;
    --force)                 FORCE=1; shift ;;
    -y|--yes)                YES=1; shift ;;
    -h|--help)               usage; exit 0 ;;
    *) err "unknown argument: $1"; usage; exit 1 ;;
  esac
done

# ---------------------------------------------------------------------------
# --migrate-projects validation (before any mutation).
#
# Source must exist and match a shape migrate-projects.py accepts: a prior
# harness root with mddocs/projects/, a legacy root with projects/, or a direct
# projects/ directory. Migration is Flow A only (source overlaps / Flow B have
# no migration target); reject --regen and --flow rehome combinations rather
# than silently ignoring the flag. Resolve to an absolute path for pass-through.
# ---------------------------------------------------------------------------
if [ -n "$MIGRATE_PROJECTS" ]; then
  if [ "$REGEN" -eq 1 ]; then
    err "--migrate-projects cannot be combined with --regen (use the ac-project-context-migration skill in the existing harness)"
    exit 1
  fi
  if [ "$FLOW" = "rehome" ]; then
    err "--migrate-projects is supported only for Flow A (empty-dir adoption); cannot combine with --flow rehome"
    exit 1
  fi
  if [ ! -d "$MIGRATE_PROJECTS" ]; then
    err "--migrate-projects source not found or not a directory: $MIGRATE_PROJECTS"
    exit 1
  fi
  MIGRATE_PROJECTS="$(cd "$MIGRATE_PROJECTS" && pwd -P)"
  if [ -d "$MIGRATE_PROJECTS/mddocs/projects" ]; then
    MIGRATE_SOURCE_DESC="harness root (mddocs/projects/)"
  elif [ -d "$MIGRATE_PROJECTS/projects" ]; then
    MIGRATE_SOURCE_DESC="harness root (projects/)"
  elif [ "$(basename "$MIGRATE_PROJECTS")" = "projects" ]; then
    MIGRATE_SOURCE_DESC="projects/ directory"
  else
    err "--migrate-projects source is not a valid prior harness: $MIGRATE_PROJECTS"
    err "expected a harness root with mddocs/projects/ or projects/, or a projects/ directory"
    exit 1
  fi
fi
if [ "${#MIGRATE_EXCLUDES[@]}" -gt 0 ] && [ -z "$MIGRATE_PROJECTS" ]; then
  err "--migrate-exclude requires --migrate-projects (it is a source-relative migration exclude glob)"
  exit 1
fi

# ---------------------------------------------------------------------------
# AP-085: --target prompt / confirm decision point
#
# If --target was omitted: prompt interactively (mirroring prompt_for_slug's
# pattern in export-framework.sh) when stdin is a TTY; fail clearly in
# non-interactive mode.
#
# Whether supplied by flag or prompt: ALWAYS echo the resolved path and
# require explicit confirmation (y/N) before mkdir -p - unless -y/--yes was
# passed for non-interactive / scripted adoption.
#
# The AP-074 convention for --target:
#   <workdir>/<toolset>/<host>/<group>/<project>
# e.g. ~/dev/git/git.example.com/acme-group/acme-project
# The suggestion below derives <workdir> from the current directory so the
# adopter sees a concrete, contextual example rather than an abstract template.
# ---------------------------------------------------------------------------
prompt_for_target() {
  # Suggest a concrete child path under the adopter's working directory:
  #   <workdir>/my-project
  # where <workdir> is the current directory, or the clone's parent when run
  # from inside the framework clone (so the project is never created inside
  # the framework tree). The .01 management-layer suffix is appended later by
  # normalize_target_plane.
  local _workdir _cwd
  _cwd="$(pwd -P)"
  case "$_cwd" in
    "$FRAMEWORK_ROOT"|"$FRAMEWORK_ROOT"/*) _workdir="$(dirname "$FRAMEWORK_ROOT")" ;;
    *) _workdir="$_cwd" ;;
  esac
  local _suggested
  _suggested="$_workdir/my-project"

  printf '\n' >&2
  printf 'No --target supplied. Where should the adopter project directory be created?\n' >&2
  printf '\n' >&2
  printf 'AP-074 convention:  <workdir>/<toolset>/<host>/<group>/<project>\n' >&2
  printf 'Example (full):     ~/dev/git/git.example.com/acme-group/my-project\n' >&2
  printf 'Example (minimal):  ~/dev/my-project\n' >&2
  printf '\n' >&2
  printf 'The .01 management-layer suffix is appended automatically (my-project -> my-project.01).\n' >&2
  printf '\n' >&2
  printf 'Suggested path:     %s\n' "$_suggested" >&2
  printf '\n' >&2
  printf 'Target directory (press Enter to accept suggestion): ' >&2
  read -r TARGET
  if [ -z "$TARGET" ]; then
    TARGET="$_suggested"
  fi
}

confirm_target() {
  # Echo the resolved --target path and require explicit y/N before mkdir -p.
  # Called whether --target came from a flag or a prompt.
  printf '\n' >&2
  printf 'Target directory:   %s\n' "$TARGET" >&2
  if [ -n "$MIGRATE_PROJECTS" ]; then
    printf 'Migrate projects:   %s\n' "$MIGRATE_PROJECTS" >&2
    printf '                    (%s -> %s/mddocs/projects/; preserve mode; source is read-only)\n' \
      "$MIGRATE_SOURCE_DESC" "$TARGET" >&2
    if [ "${#MIGRATE_EXCLUDES[@]}" -gt 0 ]; then
      printf 'Migrate excludes:   %s\n' "${MIGRATE_EXCLUDES[*]}" >&2
    fi
  fi
  printf '\n' >&2
  printf 'This directory will be created (mkdir -p) and populated with the\n' >&2
  printf 'framework export. Confirm? [y/N] ' >&2
  read -r _confirm
  case "$_confirm" in
    y|Y|yes|YES) return 0 ;;
    *)
      printf 'Aborted - re-run with --target <correct-path> to choose a different directory.\n' >&2
      exit 1
      ;;
  esac
}

# ---------------------------------------------------------------------------
# normalize_target_plane - append the `.01` management-plane suffix to TARGET.
#
# `--target` is the adopter's BASE project identity. The management layer is
# ALWAYS this base + `.01` (e.g. `myproject.v0.01` -> `myproject.v0.01.01`),
# enforced onto the `.01` namespace that the agent runtime, bench provisioning,
# and personae all key off. Benches are provisioned as siblings of that layer in
# the SAME parent (`myproject.v0.01.00`, `myproject.v0.01.02`, ...); Step 9 of
# this script provisions `.00` as a sibling worktree after the repo exists.
# Always appended - even when the base already ends in `.01`, so a base
# `myproject.v0.01` becomes the management layer `myproject.v0.01.01`. Apply
# this BEFORE the confirmation prompt so the adopter sees (and confirms) the
# real `.01` path.
# ---------------------------------------------------------------------------
normalize_target_plane() {
  TARGET="${TARGET%/}"
  local _base
  _base="$(basename "$TARGET")"
  TARGET="$(dirname "$TARGET")/${_base}.01"
}

# ---------------------------------------------------------------------------
# prompt_for_tool - interactive pick of the agent-runtime adapter (when
# --tool was NOT supplied and stdin is a TTY). The harness core is
# tool-agnostic; this only surfaces the choice so adoption never prescribes a
# tool by surprise. Default: none (bring your own). Scripted / non-interactive
# use keeps TOOL as given (or none).
# ---------------------------------------------------------------------------
prompt_for_tool() {
  printf '\n' >&2
  printf 'Agent runtime adapter? (the harness core is tool-agnostic)\n' >&2
  printf '  none      bring your own tool (default)\n' >&2
  printf '  opencode  generate opencode adapter (local config + start-opencode.sh)\n' >&2
  printf '  codex     generate codex adapter (reference + start-codex.sh)\n' >&2
  printf '\n' >&2
  printf 'Select (none/opencode/codex, default none): ' >&2
  read -r _tool_in
   case "$_tool_in" in
     ""|none)          TOOL="none" ;;
     opencode|codex)   TOOL="$_tool_in" ;;
     *) err "unknown tool: $_tool_in - defaulting to none"; TOOL="none" ;;
   esac
}

# ---------------------------------------------------------------------------
# regen_adapter - regenerate the agent runtime adapter + re-apply the model
# distribution, refreshing the framework's canonical agent source and setup
# scripts into the target. Preserves the adopter's .agents/model-profile.yaml
# so their configured models survive the refresh. Used by --regen to update a
# project to newer agents/models in place, without a full re-export.
# ---------------------------------------------------------------------------
regen_adapter() {
  local src_agents="$FRAMEWORK_ROOT/.agents"
  local dst_agents="$TARGET/.agents"
  local profile_backup=""

  # Preserve the adopter's model profile across the refresh.
  if [ -f "$dst_agents/model-profile.yaml" ]; then
    profile_backup="$dst_agents/model-profile.yaml.$$"
    cp "$dst_agents/model-profile.yaml" "$profile_backup"
  fi

  log "==> regen: refreshing canonical agent source + setup scripts"
  if [ "$DRY_RUN" -eq 1 ]; then
    dry_note "would refresh .agents/ + setup scripts from $FRAMEWORK_ROOT"
  else
    cp -f "$FRAMEWORK_ROOT/mddocs/scripts/setup/tool-adapter.sh" "$TARGET/mddocs/scripts/setup/"
    cp -f "$FRAMEWORK_ROOT/mddocs/scripts/setup/model-distribution.sh" "$TARGET/mddocs/scripts/setup/"
    chmod +x "$TARGET/mddocs/scripts/setup/tool-adapter.sh" "$TARGET/mddocs/scripts/setup/model-distribution.sh"
    # Refresh canonical agent source, leaving the adopter's model profile alone.
    ( cd "$src_agents" && tar -c --exclude='model-profile.yaml' . ) | ( cd "$dst_agents" && tar -x )
    if [ -n "$profile_backup" ]; then
      mv "$profile_backup" "$dst_agents/model-profile.yaml"
    fi
  fi

  log "==> regen: regenerating agent adapter (--tool $TOOL, --profile $PROFILE)"
  if [ "$DRY_RUN" -eq 1 ]; then
    dry_note "would run: ./mddocs/scripts/setup/tool-adapter.sh --tool $TOOL --profile $PROFILE"
  elif ! ( cd "$TARGET" && ./mddocs/scripts/setup/tool-adapter.sh --tool "$TOOL" --profile "$PROFILE" ); then
    warn "tool-adapter.sh reported a failure during regen (post-export, does not undo the tree)"
  fi

  log "==> regen: applying model distribution (--profile $PROFILE)"
  if [ "$DRY_RUN" -eq 1 ]; then
    dry_note "would run: ./mddocs/scripts/setup/model-distribution.sh --apply --profile $PROFILE"
  elif ! ( cd "$TARGET" && ./mddocs/scripts/setup/model-distribution.sh --apply --profile "$PROFILE" ); then
    warn "model-distribution.sh --apply reported a failure (optional step)"
  fi
}

# ---------------------------------------------------------------------------
# is_framework_export - 1 when the target already looks like an AgenticCore
# framework export (has the tool-adapter). Used by --regen to decide whether
# to regenerate in place (skip the full re-export) or export first.
# ---------------------------------------------------------------------------
is_framework_export() {
  [ -x "$TARGET/mddocs/scripts/setup/tool-adapter.sh" ]
}

if [ -z "$TARGET" ]; then
  if [ ! -t 0 ]; then
    err "--target is required in non-interactive mode (stdin is not a tty)"
    usage
    exit 1
  fi
  prompt_for_target
fi
# BASE_TARGET is the adopter's raw base name (the --target value as given).
# When we hand off to export-framework.sh we pass THIS so export applies the
# .01 normalization once (it is the single authority on the plane path).
# TARGET is then normalized to the `.01` management plane for this script's own
# confirmation / mkdir / Steps 6-7 bookkeeping.
BASE_TARGET="$TARGET"
normalize_target_plane

# --migrate-projects is Flow A only. An existing git repo at the normalized
# target is a Flow B (rehome) target; reject rather than letting
# export-framework ignore the migration flag in Flow B.
if [ -n "$MIGRATE_PROJECTS" ] && [ -e "$TARGET/.git" ]; then
  err "--migrate-projects is supported only for Flow A (empty-dir adoption); target is an existing git repo: $TARGET"
  exit 1
fi

# --regen against an existing framework export: refresh agent source + setup
# scripts and regenerate the adapter/models in place. Skip the full re-export,
# the mkdir confirmation, and validation - this is an in-place update, not a
# fresh adoption.
if [ "$REGEN" -eq 1 ] && ! [ "$DRY_RUN" -eq 1 ]; then
  if is_framework_export; then
    log "==> adopt.sh: --regen on an existing framework export at $TARGET"
    regen_adapter
    log ""
    log "==> adopt.sh: --regen complete for $TARGET (--tool $TOOL)"
    log "  To open an agentic session:"
    log "  cd $TARGET"
    if [ "$TOOL" = "opencode" ]; then
      log "  ./start-opencode.sh"
    else
      log "  (open your agent runtime of choice)"
    fi
    log "  Say: \"Lead-engineer, session open\""
    exit 0
  fi
  warn "--regen given but $TARGET is not yet a framework export - exporting fresh first, then regenerating."
fi

# Confirm the target path (show it back, require y/N) unless --yes was passed.
# This runs for both flag-supplied and prompted values, so doc example values
# ("./my-project.01") are never silently treated as real adopter intent.
if [ "$DRY_RUN" -eq 0 ] && [ "$YES" -eq 0 ]; then
  confirm_target
fi

# Surface the agent-runtime choice when --tool was not supplied (TTY only).
# Keeps adoption from silently prescribing a tool; default is none (BYO).
if [ "$TOOL_SET" -eq 0 ] && [ -t 0 ]; then
  prompt_for_tool
fi

if [ -n "$FLOW" ]; then
  case "$FLOW" in
    empty|rehome) ;;
    *) err "--flow must be one of: empty rehome"; exit 1 ;;
  esac
fi

# --tool selects the agent-runtime adapter to generate (tool-neutral default).
# The harness core is tool-agnostic; adapters are produced on demand.
case "$TOOL" in
  none|opencode|codex) ;;
  *) err "--tool must be one of: none opencode codex"; exit 1 ;;
esac

# --profile selects the declarative model behavior profile name (profiles.yaml).
# The value is passed through to tool-adapter.sh / model-distribution.sh and
# recorded as AGENTICCORE_PROFILE; it does not select the OpenCode/Codex model or
# provider (configure those in the runtime's own config). It must be a safe token
# because it is interpolated into a generated script. An unknown-but-safe name is
# still tolerated (resolvers fall back to profiles.yaml default_profile /
# openai-medium) so a newer profile name never hard-fails an older harness.
case "$PROFILE" in
  ''|*[!A-Za-z0-9_-]*)
    err "--profile '$PROFILE' is invalid - allowed characters: A-Z a-z 0-9 _ -"
    exit 1
    ;;
esac
case "$PROFILE" in
  openai-fast|openai-medium|openai-reasoning|bedrock-claude) ;;
  *) warn "--profile '$PROFILE' is not a known built-in profile - the resolver will fall back to profiles.yaml default_profile." ;;
esac

# --slug is not re-validated here - export-framework.sh is the single
# authority on slug validation and interactive prompting (do not reimplement
# it). An empty --slug is passed through as-is; export-framework.sh will
# prompt if stdin is a TTY, or fail with its own exit 7 otherwise.

if [ ! -x "$EXPORT_SCRIPT" ]; then
  err "export-framework.sh not found or not executable at: $EXPORT_SCRIPT"
  err "framework root resolved to: $FRAMEWORK_ROOT"
  exit 1
fi

log "==> adopt.sh: onboarding into $TARGET"
log "    framework root: $FRAMEWORK_ROOT"

# ---------------------------------------------------------------------------
# Step 3 - create the target project directory and canonicalize to an
# absolute path (AP-084, AP-085).
#
# AP-084: $TARGET may be a relative path (e.g. ./my-project.01 - the exact
# form used in README examples). adopt.sh's Steps 6 and 7 construct script
# paths like "$TARGET/mddocs/scripts/check-env.sh" and then run
# ( cd "$TARGET" && "$target_check_env" ). When $TARGET is relative, the cd
# changes cwd and the still-relative string re-resolves from the NEW cwd,
# looking for a doubly-nested path that never exists. Fix: canonicalize
# $TARGET to an absolute path once, immediately after mkdir -p (the directory
# must exist for `cd ... && pwd -P` to work), then use the absolute path for
# every downstream reference - mirroring export-framework.sh's own
# `target_abs="$(cd "$TARGET" && pwd -P)"` pattern (~line 373).
#
# AP-085 confirmation happened above; mkdir is the first mutating operation.
#
# Note: suffixing the target with .01 marks it as the lead-engineer
# management plane namespace (see the Bench Model doc). normalize_target_plane()
# above ALWAYS appends .01 to the given base - `--target ./my-project` lands at
# `./my-project.01`, and `--target ./myproject.v0.01` lands at
# `./myproject.v0.01.01` (the base's own trailing .01 is part of the project
# identity; the management-layer suffix is added on top). Benches are then
# provisioned as siblings: `./myproject.v0.01.00`, `./myproject.v0.01.02`, ...
#
# --dry-run: do NOT create the directory for real (zero side effects) -
# report only.
# ---------------------------------------------------------------------------
if [ "$DRY_RUN" -eq 1 ]; then
  dry_note "would create target directory: $TARGET (mkdir -p)"
else
  log "==> Step 3: creating target directory: $TARGET"
  mkdir -p "$TARGET"
  # AP-084: canonicalize to absolute path NOW (dir exists after mkdir -p).
  # Every downstream reference uses TARGET_ABS; TARGET retains the original
  # value for display purposes only.
  TARGET_ABS="$(cd "$TARGET" && pwd -P)"
  if [ "$TARGET_ABS" != "$TARGET" ]; then
    log "    resolved to: $TARGET_ABS"
  fi
  TARGET="$TARGET_ABS"
fi

# ---------------------------------------------------------------------------
# Step 4 - run export-framework.sh into the target.
#
# CRITICAL: capture the export's exit code explicitly (arithmetic under
# set -e requires this to not have the failure abort before we get to
# report it). On any non-zero exit, abort adopt.sh immediately and surface
# export-framework.sh's own message and exit code faithfully - no retry,
# no masking, no continuing to Steps 6-7.
# ---------------------------------------------------------------------------
EXPORT_ARGS=(--target "$BASE_TARGET" --slug "$SLUG")
[ -n "$FLOW" ] && EXPORT_ARGS+=(--flow "$FLOW")
[ "$DRY_RUN" -eq 1 ] && EXPORT_ARGS+=(--dry-run)
[ "$FORCE" -eq 1 ] && EXPORT_ARGS+=(--force)
[ -n "$MIGRATE_PROJECTS" ] && EXPORT_ARGS+=(--migrate-projects "$MIGRATE_PROJECTS")
if [ "${#MIGRATE_EXCLUDES[@]}" -gt 0 ]; then
  for _mig_exclude in "${MIGRATE_EXCLUDES[@]}"; do
    EXPORT_ARGS+=(--migrate-exclude "$_mig_exclude")
  done
fi
# AP-085: adopt.sh already confirmed --target above (or was given --yes).
# Always pass --yes to export-framework.sh so it does not prompt a second
# time for the same path that was already confirmed at this level.
EXPORT_ARGS+=(--yes)

log "==> Step 4: running export-framework.sh"
log "    ${EXPORT_SCRIPT} ${EXPORT_ARGS[*]}"

# export-framework.sh prints a cold-start "You are here" next-step block at
# the end of its own run. adopt.sh continues with Steps 5-8 (potentially
# several pages of Python install output) and prints its own final next-step
# block, so suppress the intermediate copy to keep the actionable output at
# the bottom of the screen.
export_exit=0
EXPORT_FRAMEWORK_SKIP_COLD_START=1 "$EXPORT_SCRIPT" "${EXPORT_ARGS[@]}" || export_exit=$?

if [ "$export_exit" -ne 0 ]; then
  err "export-framework.sh exited with code $export_exit - aborting adopt.sh."
  err "No further steps (Python env, toolchain check, validation, tool adapter) will run."
  err "See export-framework.sh's own output above for the specific failure."
  exit "$export_exit"
fi

log "==> Step 4 complete: export-framework.sh exited 0"

if [ "$DRY_RUN" -eq 1 ]; then
  dry_note "would run Step 5 python env (python-env.sh + build .envrc) in $TARGET"
  dry_note "would run Step 6 toolchain check (toolchain.sh --check) in $TARGET"
  dry_note "would run Step 7 validation (check-env.sh + mdbook build + MCP server initialize check) in $TARGET"
  dry_note "would run Step 8 (tool adapter) in $TARGET for --tool $TOOL (profile $PROFILE)"
  dry_note "would run Step 9 (.00 HIL workspace provisioning: provision-bench.sh --pattern h in $TARGET)"
  log ""
  log "[dry-run] zero side effects - report only. Nothing was created or written."
  exit 0
fi

# ---------------------------------------------------------------------------
# Step 5 - create the project-local Python virtualenv and validate deps.
#
# The harness's Python dependencies are pinned in requirements.txt. This step
# creates <target>/.venv, installs from requirements.txt, and validates that the
# required modules (mcp, yaml, fastmcp) import. It is tool-neutral and
# idempotent. It also builds .envrc from .envrc.template (if absent) so the
# venv is sourced on cd via direnv's `layout python`. Set up here (post-export)
# because the target tree - including requirements.txt and python-env.sh - must
# exist first. If --migrate-projects was used, Step 4 already bootstrapped
# .venv with python-env.sh so migration could import PyYAML; this step reuses
# it (idempotent) and builds/validates .envrc.
# ---------------------------------------------------------------------------
log "==> Step 5: provisioning Python environment"

validation_failed=0

target_python_env="$TARGET/mddocs/scripts/setup/python-env.sh"
if [ -x "$target_python_env" ]; then
  log "    creating .venv, installing pinned requirements, validating imports (output captured; this may take a minute)"
  python_env_log="$TARGET/.tmp/adopt-python-env.log"
  mkdir -p "$TARGET/.tmp"
  if ! ( cd "$TARGET" && "$target_python_env" ) >"$python_env_log" 2>&1; then
    warn "python-env.sh reported failures in $TARGET (venv/deps); full log: $python_env_log"
    tail -n 20 "$python_env_log" >&2 || true
    validation_failed=1
  else
    rm -f "$python_env_log"
    log "    Python environment ready (.venv + requirements validated)"
  fi
else
  warn "python-env.sh not found or not executable at: $target_python_env - skipping"
  validation_failed=1
fi

# Build .envrc from the template so the venv is sourced on cd. Always rebuild
# at adoption from the canonical .envrc.template (the export excludes .envrc,
# which is gitignored/never committed) so both the venv source and the adopter
# credential scaffold are present. The adopter fills in their real values
# afterward.
if [ -f "$TARGET/.envrc.template" ]; then
  log "    building .envrc from .envrc.template"
  cp "$TARGET/.envrc.template" "$TARGET/.envrc"
  log "    .envrc created - run 'direnv allow' once to activate the venv on cd"
else
  warn "    .envrc.template not found - skipping .envrc build"
  validation_failed=1
fi

# ---------------------------------------------------------------------------
# Step 6 - toolchain dependency check (validate / install / skip).
#
# Checks the harness's non-Python dev/docs toolchain (mdbook, typos, gh, jq).
# If a required or optional tool is missing or below its pinned version,
# offers to install/update or skip (newer-than-pinned tools are accepted as OK).
# Skipping does not fail the adoption - it prints a note about what is skipped
# and the impact, then continues. The toolchain is validated in the target but
# uses the adopter's installed tools; nothing is force-installed unless the
# adopter chooses to.
# ---------------------------------------------------------------------------
log "==> Step 6: checking toolchain dependencies"

tc_script="$TARGET/mddocs/scripts/setup/toolchain.sh"
if [ "$DRY_RUN" -eq 1 ]; then
  dry_note "would run toolchain.sh --check (and optionally --install) in $TARGET"
elif [ ! -x "$tc_script" ]; then
  warn "toolchain.sh not found or not executable at: $tc_script - skipping toolchain check"
  validation_failed=1
else
  log "    running: $tc_script --check"
  # Capture the check output without letting `set -e` abort on a non-zero
  # toolchain check: the script must continue to the install/skip decision and
  # downstream steps/final next-step block.
  tc_exit=0
  tc_output="$(cd "$TARGET" && "$tc_script" --check 2>&1)" || tc_exit=$?
  printf '%s\n' "$tc_output"
  if [ "$tc_exit" -eq 0 ]; then
    log "    toolchain OK"
  else
    if [ "$tc_exit" -eq 2 ]; then
      tc_kind="optional toolchain advisories"
    else
      tc_kind="required toolchain items need install/update"
    fi
    tc_action="skip"
    if [ "$YES" -eq 0 ] && [ -t 0 ]; then
      printf 'Toolchain: %s. Install/update now, or skip? (i=install, s=skip): ' "$tc_kind" >&2
      read -r _tc
      case "$_tc" in
        i|I|install|Install|y|Y|yes|YES) tc_action="install" ;;
        *) tc_action="skip" ;;
      esac
    fi
    if [ "$tc_action" = "install" ]; then
      log "    running: $tc_script --install"
      if ( cd "$TARGET" && "$tc_script" --install ); then
        log "    toolchain updated"
      else
        warn "toolchain --install reported a failure - continuing with the findings above"
      fi
    else
      if [ "$tc_exit" -eq 2 ]; then
        warn "Skipping optional toolchain install/update (exit 2) - optional docs/quality tools may be absent or older. Resolve later with: ./mddocs/scripts/setup/toolchain.sh --install"
      else
        warn "Skipping toolchain install/update (exit $tc_exit). Impact: docs build / docs-reviewer (typos) and quality gates may need tools that are missing or below pinned. Resolve later with: ./mddocs/scripts/setup/toolchain.sh --install"
      fi
    fi
  fi
fi

# ---------------------------------------------------------------------------
# Step 7 - validate the exported target.
#
# Runs check-env.sh and `mdbook build` INSIDE the target (the target already
# exists at this point because export-framework.sh exited 0 above). A
# validation failure here is surfaced as a non-zero exit, but it is
# POST-export - the target has already been created - so this is reported
# as a validation failure, not masked as export failure or silently ignored.
# ---------------------------------------------------------------------------
log "==> Step 7: validating exported target"

target_check_env="$TARGET/mddocs/scripts/check-env.sh"
if [ -x "$target_check_env" ]; then
  log "    running: $target_check_env"
  if ! ( cd "$TARGET" && "$target_check_env" ); then
    warn "check-env.sh reported failures in $TARGET"
    validation_failed=1
  fi
else
  warn "check-env.sh not found or not executable at: $target_check_env - skipping"
  validation_failed=1
fi

if command -v mdbook >/dev/null 2>&1; then
  log "    running: mdbook build $TARGET/mddocs/"
  if ! mdbook build "$TARGET/mddocs/"; then
    warn "mdbook build failed for $TARGET/mddocs/"
    validation_failed=1
  fi
else
  warn "mdbook not found - skipping mdbook build validation. Install with: cargo install mdbook"
  validation_failed=1
fi

# AC-0049: verify every manifest MCP server actually starts and completes the
# initialize handshake at adoption (including rag-docs). This warms each
# server's dependency environment/cache and catches a non-starting server
# before the first agent session.
mcp_check="$TARGET/mcp/mcp-config.py"
if [ -f "$mcp_check" ] && command -v python3 >/dev/null 2>&1; then
  log "    checking MCP servers initialize (mcp-config.py --check-servers)"
  if ! ( cd "$TARGET" && python3 mcp/mcp-config.py --check-servers ); then
    warn "one or more manifest MCP servers failed the initialize handshake in $TARGET"
    validation_failed=1
  fi
else
  warn "mcp/mcp-config.py not found at $mcp_check - skipping MCP server startup check"
  validation_failed=1
fi

if [ "$validation_failed" -eq 1 ]; then
  err "Step 7 validation reported failure(s) - see warnings above."
  err "The target has already been created by export-framework.sh; this failure is"
  err "post-export and does not undo it. Resolve the reported issue(s), then re-run"
  err "check-env.sh / mdbook build directly in $TARGET."
else
  log "==> Step 7 complete: validation passed"
fi

# ---------------------------------------------------------------------------
# Step 8 - generate/configure the agent-runtime adapter (tool-adapter.sh).
#
# The harness core is TOOL-AGNOSTIC (roles, process, benches, MCP servers).
# tool-adapter.sh emits an OPTIONAL adapter for a chosen runtime, driven by
# --tool (default: none = bring your own). It does not prescribe a tool.
# ---------------------------------------------------------------------------
TOOL_ADAPTER="$TARGET/mddocs/scripts/setup/tool-adapter.sh"
if [ -x "$TOOL_ADAPTER" ]; then
  log "==> Step 8: configuring tool adapter (--tool $TOOL, --profile $PROFILE)"
  if ! ( cd "$TARGET" && "$TOOL_ADAPTER" --tool "$TOOL" --profile "$PROFILE" ); then
    warn "tool-adapter.sh reported a failure in $TARGET (post-export, does not undo the export)"
  fi
else
  warn "tool-adapter.sh not found at: $TOOL_ADAPTER - skipping tool adapter generation"
fi

# --regen on a freshly exported/new target: refresh + regenerate agent source and
# re-apply the model distribution (idempotent; the existing-target path already
# exited above).
if [ "$REGEN" -eq 1 ]; then
  regen_adapter
fi

# ---------------------------------------------------------------------------
# Step 9 - provision the .00 HIL workspace (Pattern H).
#
# .00 is a git worktree of the .01 repo on branch workspace/owner, so it can
# only be created after export-framework.sh has initialized the repo and made
# the initial commit (and after the adapter is settled). HIL-run adopt.sh is
# the explicit HIL action that creates it; agents never auto-provision .00.
# Refuse to overwrite an existing sibling .00. Only record .00 in
# bench-registry.yaml after provisioning succeeds; failure is post-export
# validation failure (exit 8), leaving .00 absent and unrecorded.
# Finally, commit adoption-managed tracked changes in .01 (registry append +
# adapter outputs) with git add -u on managed paths only, leaving untracked
# customer files untouched and the .01 working tree clean after adoption.
# ---------------------------------------------------------------------------
hil_bench_dir=""
log "==> Step 9: provisioning .00 HIL workspace"
hil_provision="$TARGET/mddocs/scripts/provision-bench.sh"
_tmp_target="${TARGET%/}"
_target_base="$(basename "$_tmp_target")"
_project_base="$(printf '%s' "$_target_base" | sed 's/\.[0-9]*$//')"
hil_bench_dir="$(dirname "$_tmp_target")/${_project_base}.00"
if [ -e "$hil_bench_dir" ]; then
  warn ".00 HIL workspace already exists at: $hil_bench_dir - refusing to overwrite; leaving it untouched"
  validation_failed=1
elif [ ! -x "$hil_provision" ]; then
  warn "provision-bench.sh not found or not executable at: $hil_provision - skipping .00 provisioning"
  validation_failed=1
else
  log "    provisioning: $hil_provision --pattern h (from $TARGET)"
  if ! ( cd "$TARGET" && "$hil_provision" --pattern h ); then
    warn "provision-bench.sh --pattern h reported a failure in $TARGET - .00 not recorded in bench-registry.yaml"
    hil_bench_dir=""
    validation_failed=1
  elif [ ! -d "$hil_bench_dir" ]; then
    warn ".00 HIL workspace directory not found after provisioning: $hil_bench_dir"
    hil_bench_dir=""
    validation_failed=1
  else
    log "    .00 HIL workspace ready: $hil_bench_dir"
    adopt_date="$(date -u +%Y-%m-%d)"
    # Seed carries .01 only. Add .00 only after successful provisioning; keep
    # comments intact by appending the entry rather than rewriting the file.
    hil_registry="$TARGET/bench-registry.yaml"
    if [ -f "$hil_registry" ] && ! grep -q '^  - id: "\.00"' "$hil_registry"; then
      {
        printf '\n  - id: ".00"\n'
        printf '    pattern: H\n'
        printf '    branch: workspace/owner\n'
        printf '    ticket: ""\n'
        printf '    status: active\n'
        printf '    locked: true\n'
        printf '    created: "%s"\n' "$adopt_date"
        printf '    notes: "HIL workspace - never tear down"\n'
      } >> "$hil_registry"
    fi

    # Working-tree cleanup: commit adoption-generated tracked changes in .01
    # (registry .00 append + adapter outputs) so fresh adoption ends clean.
    # Stage ONLY adoption-managed tracked paths (git add -u); never stage
    # untracked/customer files (Flow B customer files stay untouched).
    cleanup_paths=()
    for _cp in bench-registry.yaml start-opencode.sh start-codex.sh .opencode/agents .codex/agents AGENT.md AGENTS.md; do
      [ -e "$TARGET/$_cp" ] && cleanup_paths+=("$_cp")
    done
    if [ "${#cleanup_paths[@]}" -gt 0 ] \
       && [ -n "$(git -C "$TARGET" status --porcelain -- "${cleanup_paths[@]}" 2>/dev/null)" ]; then
      if git -C "$TARGET" add -u -- "${cleanup_paths[@]}"; then
        if git -C "$TARGET" diff --cached --quiet; then
          log "    no adoption-generated tracked changes to commit"
        else
          adopt_commit_msg="chore: register .00 HIL workspace and finalize adopter setup"
          [ -n "${SLUG:-}" ] && adopt_commit_msg="$adopt_commit_msg [$SLUG]"
          log "    committing adoption-generated .01 changes: $adopt_commit_msg"
          if git -C "$TARGET" commit -q -m "$adopt_commit_msg"; then
            log "    .01 working tree cleaned (adoption changes committed)"
          else
            warn "could not commit adoption-generated .01 changes; commit them manually in $TARGET"
            validation_failed=1
          fi
        fi
      else
        warn "could not stage adoption-generated .01 changes; commit them manually in $TARGET"
        validation_failed=1
      fi
    fi
  fi
fi

log ""
log "Adoption complete - adopter management plane ready"
log "  Target:  $TARGET  (.01 management plane)"
if [ -n "$hil_bench_dir" ] && [ -d "$hil_bench_dir" ]; then
  log "  HIL:     $hil_bench_dir  (.00 HIL workspace, Pattern H, locked)"
fi
adopt_release="$(grep '^release:' "$TARGET/framework-version.txt" 2>/dev/null | cut -d' ' -f2- || true)"
if [ -n "${adopt_release:-}" ]; then
  log "  Release: $adopt_release"
fi
log ""
if [ "$validation_failed" -eq 1 ]; then
  warn "One or more post-export steps above reported a failure - review before proceeding."
  log ""
fi
log "Model profile (--profile $PROFILE): recorded as AGENTICCORE_PROFILE in the generated"
log "start script and passed to tool-adapter/model-distribution. The declarative profile"
log "axes live in profiles.yaml; this does not select the OpenCode/Codex model or"
log "provider - configure the runtime model separately (opencode.json,"
log "opencode.json.local, global opencode config, or opencode run -m)."
log ""
log "Benches: .00 (HIL) / .01 (lead-engineer) / .02+ (worker). Read more:"
log "  mddocs/management/reference/adoption/bootstrap-new-project.md"
log ""
log "Later, to refresh agents/models without a full re-adopt:"
log "  ./mddocs/scripts/setup/adopt.sh --target <base> --tool $TOOL --profile $PROFILE --regen"
log ""
if [ "$TOOL" = "none" ]; then
  log "No runtime adapter was generated. To generate one:"
  log "  ./mddocs/scripts/setup/tool-adapter.sh --tool <opencode|codex>"
  log "See mddocs/management/tooling/tooling-contract.md."
elif [ "$TOOL" = "opencode" ]; then
  log "The opencode adapter was generated: local opencode.json + start script."
else
  log "The codex adapter was generated (.codex/ reference + start script)."
fi
log ""
log "Persona: as an adopter you operate as lead-engineer for your own project -"
log "distinct from framework development (baseline-steward)."
log ""
log "Carrying existing project contexts from a prior harness?"
log "  Ask your agent to run the ac-project-context-migration skill (see mddocs/scripts/migrate-projects.md)."
log ""
log "Next step:"
log "  cd $TARGET"
if [ "$TOOL" = "none" ]; then
  log "  [open your agent runtime of choice]"
elif [ "$TOOL" = "opencode" ]; then
  log "  ./start-opencode.sh     # (or: opencode)"
else
  log "  ./start-codex.sh        # (or: codex)"
fi
log "  Say: \"Lead-engineer, session open\""

if [ "$validation_failed" -eq 1 ]; then
  exit 8
fi

exit 0
