---
id: SDX-002
document_type: index
status: active
lifecycle: active
domain: Management
---

# Hooks and Utilities

Standalone scripts used as hooks or session utilities.

| Script | Language | Purpose |
|--------|----------|---------|
| [statusline-command.sh](statusline-command.md) | zsh | Display bench name, branch, agent, and context % in the session status line |
| [update-summary-on-adr-write.py](update-summary-on-adr-write.md) | python3 | PostToolUse hook - auto-insert new ADR rows into the active ADR index (`mddocs/management/governance/decisions/index.md`) on Write |
| [reconcile-metadata-registry.py](reconcile-metadata-registry.md) | python3 | Reconcile the metadata-standard §8 registry against `.meta.yaml` metadata; `--check` exits 1 on drift |
| [generate-summary.py](generate-summary.md) | python3 | Render the mdBook nav (`SUMMARY.md`) from `nav.yaml`; `--check` exits 1 on out-of-sync or missing path |
| [migrate-projects.py](migrate-projects.md) | python3 | Carry a prior harness's `projects/<context>/` into this harness's projects plane and rewire the nav; `--mode recover` adds missing files per file into an already-populated context with a disposition contract |

**statusline-command.sh** - deploy to `~/.opencode/statusline-command.sh` (or configure
in `opencode.json`). Reads JSON from stdin and outputs a formatted status line showing
the bench name extracted from the working directory path, current branch, active agent,
and context window percentage.

**update-summary-on-adr-write.py** - configure as a `PostToolUse` hook in the
machine-local runtime settings generated from `.core/bootstrap/settings.local.json.template`
for the Write tool event.
Fires when an ADR file matching `mddocs/management/governance/decisions/adr-*.md` is
written (the forward-only active location, per ADR-0029 D1 / ADR-0035), reads the
title/status/date, and inserts a row into the active ADR index
`mddocs/management/governance/decisions/index.md`. Historical ADRs under `mddocs/adr/`
are not touched. Exits 0 silently if the file is not an active-location ADR or if the
row is already present.

**reconcile-metadata-registry.py** - scans every `*.meta.yaml` companion under
`mddocs/scripts/`, derives each artifact's classification (the four-class model in
`metadata-standard.md` §3), and compares it against the registry table (§8). The
per-artifact `.meta.yaml` is authoritative; the tool reports any drift (missing,
orphan, or mismatched rows) and prints the canonical registry. Pass `--check` to
exit 1 on drift - useful as a pre-commit/CI gate. Run it from the repository root:
`python3 mddocs/scripts/reconcile-metadata-registry.py --check`.

**generate-summary.py** - renders `mddocs/SUMMARY.md` (the mdBook sidebar) from the
declarative manifest `mddocs/nav.yaml`. Titles are the curated labels in the manifest;
each `path` is verified to resolve (fail-closed). Pass `--check` to exit 1 if
`SUMMARY.md` is out of sync with `nav.yaml` or a nav path is missing (a docs gate in
`validate-docs.sh`). Pass `--warn-labels` to report curated-label vs file-H1
mismatches (mdBook MDBOOK023, advisory). `--init` bootstraps `nav.yaml` from an
existing `SUMMARY.md`. Run from the repository root:
`python3 mddocs/scripts/generate-summary.py --check`.

**migrate-projects.py** - carries a prior harness's project documentation into this
harness's `projects/` plane (ADR-0029 Q5) and rewires the nav. The harness entry
point is the [`ac-project-context-migration`](../../.agents/skills/ac-project-context-migration/SKILL.md)
skill (agent activity); this script is its deterministic mechanics. The
destination is implicit (the harness containing the script; no `--destination`
flag) - run the copy in the target harness from its repo root. `--source` accepts a
harness root with `mddocs/projects/` or `projects/`, or a direct `projects/` directory;
the source is read-only. Preserve/raw import (`--mode preserve`, ADR-0049; selected by
`adopt.sh`/`export-framework.sh --migrate-projects`) preflights full coverage
(tracked/local-only, excluded/nested-repo/symlink, uncovered paths), minimally repairs
context `index.md` (ADR-0031, preserving stable CTX IDs, fail-closed on malformed YAML),
copies project files byte-for-byte with transient SHA-256 verification, records
compact provenance in `mddocs/projects/migration-manifest.yaml` plus per-context
`migration.manifest.yaml` snapshot summaries (per-file hashes opt-in with
`--record-file-hashes`), and treats metadata/link/anchor/em-dash/nav/non-secret privacy/assurance
findings as advisory. Only secrets/credentials/CUI block; links outside `mddocs/` are
opaque and not verified/rewritten. It still merges destination contexts/nav, prunes
stale project-nav targets, registers contexts in `projects/index.md`, and regenerates
`SUMMARY.md`. Dry-run by default; `--yes` to apply; `--report <path>` for the report.
`--mode recover` is the additive recovery flow for an already-populated adopter release:
it copies missing files per file into an existing context and records a per-path
disposition contract (`verified copy` | `already present` | `explicitly excluded` |
`pending inspection` | `HIL decision required`), escalating genuine policy boundaries
to the HIL (ADR-0043 D5). Run from the target harness repository root:
`.venv/bin/python mddocs/scripts/migrate-projects.py --source <dir> --mode preserve --yes`, or
`.venv/bin/python mddocs/scripts/migrate-projects.py --source <dir> --mode recover --yes`.
