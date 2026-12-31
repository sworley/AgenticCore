---
category: Governance
---

# ADR-0049: Project-Plane Preserve Import and Reference Policy

**Date:** 2026-12-30
**Status:** accepted
**Supersedes:** -
**Superseded by:** -

## Context

Bulk project-context migration from a prior harness exposed a policy mismatch.
`migrate-projects.py` applied framework-management documentation gates
(metadata vocabulary, em-dash, broken link/anchor, nav target, non-secret
privacy, and ensure-before-trust assurance) to adopter-owned project content.
On a real prior harness this produced thousands of findings, prompted per-file
customer-source ownership interrogation, and asked the HIL to replace project
activity artifacts (scripts, patches, dashboards, investigation snapshots) with
references.

The harness is a development-surface framework. An adopter harness repository
is private and adopter-internal (ADR-0042 D5), and project-context content is
the adopter's own work memory. The harness must not make project-content
decisions, must not verify references to code or resources outside `mddocs/`,
and must not require per-file adjudication for a bulk import. At the same time,
existing metadata must not be lost, context identity must stay governed, and
migration provenance must be trackable across runs.

## Decision

### D1 - Preserve import is the default project-plane import mode

`migrate-projects.py --mode preserve` is the recommended raw project-import
mode and the mode used by `export-framework.sh --migrate-projects` and
`adopt.sh --migrate-projects` (ADR-0015/ADR-0033):

- Copy project-context files byte-for-byte with SHA-256 verification (including
  images, binaries, and session databases as opaque artifacts; no OCR or
  embedded-text verification).
- Keep structural gates blocking: source validation, source/destination overlap
  guard, path containment, symlink/non-following and nested Git repository
  exclusion, minimal ADR-0031 context `index.md` repair (stable CTX IDs
  preserved; malformed YAML fails closed), and registry/nav merge.
- Report framework-doc gates as advisory counts, not failures: metadata
  vocabulary, redirect contract, em-dash, project/management links and anchors,
  nav targets, non-secret privacy patterns, uncovered top-level paths, and
  assurance-manifest mismatches.
- Preserve uncovered top-level project files/directories in place as unscoped
  content and record them in the migration ledger.
- Keep **secrets, credentials, tokens, and CUI/classification-marked data**
  absolutely blocking (ADR-0042 D6 / ADR-0016). A detected item must be
  excluded or redacted before apply; it is never copied silently.
- The legacy strict `adopt` mode remains available for explicitly curated
  imports; `recover` remains the additive disposition/conflict flow.

### D2 - Reference policy: the harness only inspects targets under `mddocs/`

Project-context content is copied as-is and never rewritten except the minimal
context-index repair. For links found in project documents:

- Links resolving inside `mddocs/projects/` are project content: unchanged, not
  rewritten, and at most advisory if unresolved.
- Links resolving inside `mddocs/` management plane (ADRs, runbooks, standards)
  are framework-owned: the harness may verify them and may suggest relinking a
  redirect stub to its canonical target. Automatic relinking is opt-in only
  (`--relink-mddocs`); default preserve copies the original link.
- Links resolving outside `mddocs/` (customer `.00` code, repository paths,
  host paths, external URLs) are opaque: the harness does not verify, rewrite,
  or count them as broken. Keeping those references working is the HIL's
  responsibility, not a harness project-content decision.

### D3 - Migration provenance is recorded at the projects-plane top level

The harness records migration provenance without adding metadata to every
project document:

- `mddocs/projects/migration-manifest.yaml` is the tracked, append-only
  top-level ledger. It records migration id, mode, timestamps, source root and
  revision, target revision, source snapshot SHA-256, copied file count,
  contexts (id/name/status/file count/snapshot SHA-256/index repair/manifest
  path), unscoped paths, excluded paths, advisory counts, and blocking results.
  It is the durable "previously migrated" marker for repeat runs.
- Each imported context carries a compact sidecar
  `mddocs/projects/<context>/migration.manifest.yaml` with migration id, mode,
  source revision, file count, context source-snapshot SHA-256, and index-repair
  summary. It does **not** persist a per-file hash map by default. Per-file
  source/destination SHA-256 entries are opt-in only via
  `migrate-projects.py --record-file-hashes` (for a one-off forensic audit),
  and unscoped paths are recorded as paths without individual hashes by default.
- Copy-time SHA-256 verification remains mandatory for every copied file
  (source vs destination) and is transient; persisted provenance is the compact
  snapshot digest, not a governance ledger of every file's hash.
- These provenance files are destination-owned, reserved/ignored by project
  inventory and copy loops, and are not a substitute for ADR-0044 assurance
  certification. They record what was imported and from where; they do not
  claim review verification.
- A later preserve run detects prior migration entries in the ledger and
  reports them; existing destination contexts are left intact (use `recover`
  for additive missing-file recovery).

### D4 - Framework metadata and privacy gates are plane-scoped

The framework documentation gates apply to the management plane and shipped
framework files, not to imported project-context content:

- `reconcile-metadata-registry.py` excludes project-plane content
  (`mddocs/projects/**` except `projects/index.md`) from
  document_type/category/redirect/classification-ID reconciliation;
  `mddocs/projects/index.md` remains framework-owned and scanned.
- `check-links.sh` accepts `--exclude-project-contexts`; `validate-docs.sh`
  passes it so project-plane content cannot fail the management-plane link
  and em-dash gate. Management docs, `mddocs/projects/index.md`, and generated
  nav targets remain checked.
- `check-privacy.sh` excludes project-plane content (`mddocs/projects/**` except
  `projects/index.md`) from the adopter-internal identifier scan while keeping
  framework-shipped files clean.
- `generate-summary.py` continues to validate nav targets; preserve mode prunes
  stale project-nav targets before merging so generated navigation stays valid.

### D5 - Customer source boundary is repository-level

"Never copy customer source" means the customer's canonical source repository
or checkout (normally a nested Git repository in `.00`) stays in its own repo
and is excluded, not copied. Project-activity artifacts that live under the
project context (code snippets, patches, deployment scripts, dashboards,
investigation snapshots, screenshots, session databases) are part of the
project knowledge and copy as-is. The harness does not replace them with
references by default and does not ask the HIL to prove per-file ownership.
Nested Git repositories and symlinks remain excluded and reported.

### D6 - Skill and documentation behavior

`ac-project-context-migration` defaults to preserve import, asks for one HIL
scope approval, reports only secrets/credentials/CUI as blocking, and treats
non-secret findings as advisory. It no longer performs per-file
customer-source/assurance interrogation for bulk imports; `recover` keeps its
explicit per-path disposition contract for additive conflict handling.

## Consequences

**Positive:**

- Bulk project migration carries project knowledge straight across without
  thousands of framework-gate findings or per-file provenance exercises.
- Context identity (CTX), registry, and nav remain governed; provenance is
  trackable through a top-level ledger and per-context sidecars.
- The harness stays out of project-content decisions and never validates or
  rewrites references outside `mddocs/`.
- Secrets/credentials/CUI remain absolute blockers in every plane.

**Negative / Trade-offs:**

- Imported project docs may contain legacy metadata, broken project links, or
  stale references that are no longer detected as blocking by the harness;
  the adopter owns those project-content decisions.
- An explicit opt-in (`--relink-mddocs`) is required when management-plane
  redirect links should be rewritten.
- Preserve provenance records are not certification; ADR-0044 trust decisions
  still require `recover`/`--certify-bundle`.

**Neutral:**

- ADR-0042 (plane separation / absolute prohibited content), ADR-0044
  (assurance), ADR-0031 (project-context contract), and ADR-0016 (secrets)
  remain authoritative for their own scope; this ADR extends their application
  to project-plane imports.

## Implementation Notes

- `mddocs/scripts/migrate-projects.py` (SH-0055) adds `--mode preserve`,
  `--relink-mddocs`, and opt-in `--record-file-hashes`, writes the compact
  `migration-manifest.yaml` + per-context sidecars (snapshot digests, not
  per-file maps by default), and applies the three-zone link policy.
- `mddocs/scripts/export-framework.sh` and `mddocs/scripts/setup/adopt.sh`
  invoke preserve mode for `--migrate-projects`.
- `mddocs/scripts/reconcile-metadata-registry.py`, `check-links.sh`,
  `check-privacy.sh`, and `validate-docs.sh` implement the plane-scoped gate
  exclusions.
- Tests in `tests/test_migrate_projects.py` cover raw copy, advisory counts,
  secret blocking, link policy, unscoped content/nav pruning, opt-in relink,
  and provenance/previously-migrated detection; static guards live in
  `tests/test_adopt_00_cleanup.py`.

## Related

- [ADR-0042: Plane Separation and Trust-Boundary Content Privacy](adr-0042-plane-separation-trust-boundary-content-privacy.md)
- [ADR-0044: Project-Context Assurance / Certification Contract](adr-0044-project-context-assurance-certification.md)
- [ADR-0031: Project Contexts and CTX Identifiers](adr-0031-project-contexts-ctx-identifiers.md)
- [ADR-0016: Agentic Toolchain Secret Management](../../../adr/adr-0016-agentic-toolchain-secret-management.md)
