#!/usr/bin/env bash
# start-opencode.sh - launch opencode in this project with its local config.
# cd'ing here isolates the directory so opencode picks up ./opencode.json;
# your global ~/.config/opencode still applies (deep-merged).
#
# AGENTICCORE_PROFILE records the resolved model profile (profiles.yaml) so a
# profile-aware launcher can honor it. Override at runtime with:
#   AGENTICCORE_PROFILE=<name> ./start-opencode.sh
set -euo pipefail
export AGENTICCORE_PROFILE="${AGENTICCORE_PROFILE:-openai-medium}"
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if ! command -v opencode >/dev/null 2>&1; then
  echo "opencode is not installed. AgenticCore ships the config/adapters but not the runtime." >&2
  echo "Install an AgenticCore-compatible runtime (see the README requirements table and" >&2
  echo "mddocs/reference.architecture/tooling-contract.md), or run the harness with your own tool." >&2
  exit 1
fi
exec opencode "$@"
