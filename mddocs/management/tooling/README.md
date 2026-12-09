---
id: SDX-005
document_type: index
status: active
lifecycle: active
domain: Management
category: Tooling
---

# Tooling

**Top:** [Management plane](../index.md)

**Purpose.** Canonical home for reusable framework tooling, implementation,
schemas, tests, documentation scripts, and rendering assets. Each artefact is
classified per the
[script metadata standard](../../scripts/metadata-standard.md), and the registry
(sections 8 and 8.1) is the navigation aid; each artefact's own frontmatter or
`.meta.yaml` companion is authoritative.

## Contents

- `scripts/` - team-workspace provisioning + adoption toolchain
  (`template-deploy.sh`, `team-adopt.sh`, `adoption_state.py`,
  `receipt_check.py`, `create_venv.py`, `install_dependencies.py` and their
  tests) and the mdBook validation/build helpers (`validate_book.py`,
  `build.sh`).
- `git-hooks/` - the git commit guardrail (`pre-commit` + tests + index):
  scans staged blobs for secrets/credentials and blocks unsafe path roots.
- `python/requirements/` - verified dependency locks and the dependency-target
  pin (`verified-target.json`) for the adopting project's runtime/test set.
- `mddoc-assets/` - mdBook navigation rendering assets (collapsible sidebar and
  external-link behavior).
- `project_protection/` - project protection profile schema and its checks
  (including the `requirements-test.txt` compatibility pointer).
- `mcp/` - MCP server documentation, one section per server
  ([`mcp-rag-docs`](mcp/mcp-rag-docs/README.md),
  [`review-ledger`](mcp/review-ledger/README.md)). Native runtime code stays at
  the harness runtime anchors (`mddocs/mcp/mcp-rag-docs/server.py`,
  `mcp/review-ledger/`), referenced not moved.

**Owner:** maintained by the harness. The shipped adoption surface is governed
by ADR-0015 D-9: what ships to an adopter workspace is the
`allowed_in_adopter_repos: true` set, so this tooling is part of the supported
surface.

**Adopter-facing tooling (ADR-0043).** The team-workspace provisioning toolchain
(`template-deploy.sh`, `team-adopt.sh`, `adoption_state.py`, `receipt_check.py`,
`create_venv.py`, `install_dependencies.py` and their tests), the git commit
guardrail (`git-hooks/`), the harness dependency locks
(`python/requirements/`), and the project-protection test-requirements pointer
are **adopted as adopter-facing tooling** (`runtime_context: adopter`). They run
and are validated in an **adopting project**'s development context, which has the
consuming project's `pyproject.toml` and its generated lock files that are not
present in this packaging-free framework repo. Per ADR-0043, being unverifiable
in the framework repo does not make an adopter-facing artifact rejectable; a
guardrail may never be the basis for removing it. Each such artifact declares a
non-empty `adopter_verify` contract in its `.meta.yaml`.

Build and validation sources, commands, and prerequisites are in the
[mdBook build runbook](../agentic/procedures/build-publish-mddocs.md).
Mermaid rendering stays wired at the `mddocs/` root per the taxonomy
reconciliation (AC-0013); this home's `mddoc-assets/` supply the sidebar and
external-link navigation behavior, referenced from `book.toml` under
`[output.html]`.

Exclude dependency directories, caches, generated books, customer collectors,
and historical migration scripts.

Place reusable components here unless another Management subsystem owns them,
such as MCP infrastructure under `management/tooling/mcp/`. Put project-specific
tooling under the corresponding project namespace. Installed environments and
transient artifacts stay in approved workspace-local state directories, not the
maintained corpus. This convention does not itself move existing root-level
components.
