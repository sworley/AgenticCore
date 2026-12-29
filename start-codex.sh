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
export AGENTICCORE_PROFILE="${AGENTICCORE_PROFILE:-openai-medium}"
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if ! command -v codex >/dev/null 2>&1; then
  echo "codex is not installed. AgenticCore ships the config/adapters but not the runtime." >&2
  echo "Install an AgenticCore-compatible runtime (see the README requirements table and" >&2
  echo "mddocs/management/tooling/tooling-contract.md), or run the harness with your own tool." >&2
  exit 1
fi
exec codex "$@"
