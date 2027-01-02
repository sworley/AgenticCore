# AgenticCore Configuration Guide

<!-- schema: configuration/v1 -->

## Overview

AgenticCore requires minimal hard requirements. Everything else is an adopter choice.
The harness is tool-agnostic; the runtime adapter is generated from `.agents/` and the
MCP manifest.

## Hard Requirements

| Tool | Purpose | Min version |
|---|---|---|
| `git` | Worktree model, version control, provenance | 2.30+ (worktree support) |
| `bash` / `zsh` | Script execution, session shell | Any modern version |
| Python 3 | Hook execution, MCP servers, audit logging | 3.8+ |
| Agent runtime | OpenCode or Codex adapter (or another compatible runtime) | See tool documentation |

The runtime itself is not shipped by the harness. OpenCode and Codex are generated as
thin adapters from `.agents/` and `mcp/manifest.json` (ADR-0047/ADR-0053).

## Environment Variables

Project-specific required variables are declared (names only) in `.env-required` and
validated by `./mddocs/scripts/check-env.sh` at session open. Values are injected by
direnv, `.envrc`, or the shell profile - never stored in `.env-required`.

Common variables to consider:

| Variable | Purpose | Required |
|---|---|---|
| `AGENTICCORE_PROFILE` | Declarative model-behavior profile name recorded by the launcher | No |
| `GIT_HOST` / `GIT_TOKEN` | Git API access for the framework `git-sync.sh` helper | Only for git-sync |
| `MCP_DOCS_ROOT` | Docs root for `mcp-rag-docs` if overridden | No |
| `LLM_BASE_URL` / `LLM_MODEL` / `LLM_API_KEY` | Runtime/model endpoint settings where the runtime consumes them | Runtime-specific |

Model behavior profiles live in `profiles.yaml` and are not a model selector. Configure
the actual provider/model in the runtime's own config (`opencode.json`/global OpenCode
config, or Codex config).

## Environment Bootstrap

`.core/scripts/configure.sh` validates the environment, required tracked files
(`tasks.yaml`, `bench-registry.yaml`, `.core/Core.md`, `.core/invariants.md`), the Git
repository, and hook-script wiring. Benches are peer `<project>.<NN>` `git worktree`
directories outside the repository (`.00` HIL workbench, `.01` management plane, `.02+`
worker benches); do not create `.00`/`.01`/`.02` directories inside the repository.

## Adoption

`mddocs/scripts/setup/adopt.sh` is the implemented one-command adoption entry point. It
orchestrates `export-framework.sh`, validates the target, provisions the optional
runtime adapter (OpenCode/Codex/none), sets up the project environment, and provisions
the sibling `.00` HIL worktree. Local Git is initialized at adoption; a remote is
optional and HIL-decided (ADR-0051).

See [Bootstrap New Project](management/reference/adoption/bootstrap-new-project.md) and
[Getting Started](management/reference/adoption/getting-started.md).

## External Dependencies

AgenticCore is infrastructure-neutral. External concerns are consumed via configuration:

| Concern | Integration point |
|---|---|
| LLM inference | Runtime configuration / environment variables |
| Git hosting | Optional remote (local Git is the baseline; remote is HIL-decided) |
| Credentials | Injected via environment or vault at deploy time |
| MCP servers | Declared once in `mcp/manifest.json`; rendered per runtime by `mcp/mcp-config.py` |
| CI/CD, deployment, container runtime | Outside the harness; adopting repository/infrastructure concern |
