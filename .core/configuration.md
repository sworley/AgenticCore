# .core/configuration.md - AgenticCore Configuration Reference

<!-- schema: configuration/v1 -->

> **Canonical configuration guide:** [`mddocs/configuration.md`](../mddocs/configuration.md).
> This file is a compatibility pointer; do not duplicate configuration documentation
> here. The documentation authority order is ADRs > `mddocs/AGENTICCORE_SPEC.md` >
> derived docs (ADR-0052).

Key current facts:

- Supported runtime adapters are generated from `.agents/` (`sync-agents.sh`) and the
  MCP manifest (`mcp/manifest.json` + `mcp/mcp-config.py`); OpenCode and Codex are the
  supported project adapters (ADR-0047/ADR-0053).
- Project-specific environment variable names live in `.env-required`; values are
  injected via direnv/environment.
- `mddocs/scripts/setup/adopt.sh` is implemented (not a future feature); local Git is
  initialized at adoption and a remote is optional and HIL-decided (ADR-0051).
- `.core/scripts/configure.sh` validates the environment and tracked harness files.
  Benches are peer `<project>.<NN>` worktrees outside the repository.
