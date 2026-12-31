---
name: ac-project-context-migration
description: Migrate a prior harness's project contexts (projects/<context>/) into a freshly adopted harness using preserve/raw import (ADR-0049): carry project knowledge byte-for-byte, record migration provenance, allocate the CTX slug, seed the context index, wire the projects plane nav, and run the migrate-projects.py script. Use when carrying projects/ content into a new harness, after adopt.sh, or re-adopting existing contexts.
allowed_in_adopter_repos: true
document_type: reference
domain: Management
category: Operations
process: project-context-migration
---

# Project Context Migration

Carry a prior harness's `projects/<context>/` documentation into a freshly
adopted harness so the contexts, their docs, and the nav all come across. This
skill is the **primary entry point** (an agent activity): the HIL asks the
lead-engineer in the target harness to run it, owns the boundary classification
and LGTM, and does not run the script by hand. The skill is the **judgment
half**; the deterministic mechanics are
[`mddocs/scripts/migrate-projects.py`](../../../mddocs/scripts/migrate-projects.md)
(SH-0055).

**Destination and run root.** The script's destination is implicit: the harness
repo that contains the script (`<target-harness>/mddocs/projects/`). There is no
`--destination` flag. Run the copy in the **target** harness from its repo root
(`--source ../prior-harness`); never invoke the prior harness's copy to target
it.

> **Distinct from harness upgrade.** Project migration (projects plane) is not the
> ancestry-gated harness upgrade (management plane, `upgrade-check.sh`). It is a
> copy + rewire of `projects/` content only.

## Step 0 - One HIL scope approval (do first)

Decide the **scope** once, at the repository level (ADR-0049). Do not turn this
into a per-file ownership or provenance exercise:

| Content is... | Goes to | Stays... |
|---|---|---|
| Project-context documentation and activity artifacts (indexes, activities, artifacts, decisions, evidence, references, scripts, patches, dashboards, investigation snapshots, images, session DBs) | `projects/<context>/` | copied as project knowledge under preserve import |
| Customer source **repository/checkout** (a nested Git repo in `.00`) | the customer's own repo | excluded/referenced; never copied into the harness repo (ADR-0006 / ADR-0042) |
| Harness internals (framework scripts, governance, runbooks, ADRs) | `management/` | unchanged |

The boundary is **repository-level**, not file-type-level. Code snippets,
patches, deployment scripts, dashboards, screenshots, and session databases in
project activities are project artifacts and copy as-is; the harness does not
replace them with references by default and does not ask the HIL to prove
per-file ownership. Nested Git repositories and symlinks are excluded
mechanically.

Ask the HIL for **one approval of the import scope** (contexts/paths and any
secret exclusion). Non-secret findings are advisory; only
secrets/credentials/CUI block. References outside `mddocs/` (customer code,
repo paths, host paths, external URLs) are HIL-owned and are neither verified
nor rewritten by the harness.

## Step 1 - Source and eligibility

- If the docs live under `.00` (HIL plane), moving them is a **per-action HIL
  direction** (Invariant 7) - state the control and wait for the explicit
  direction, don't improvise.
- If the docs are already tracked in the harness repo, no `.00` content is
  involved; migrate directly.

## Step 2 - Allocate the CTX slug

Use the project's existing slug. The context `index.md` carries `id: CTX-<SLUG>`
(uppercase), per ADR-0031/ADR-0033. Keep it stable.

## Step 3 - Seed / repair the context index

Each context needs a valid `index.md` (ADR-0031 contract):

```yaml
---
schema_version: "1.0"
id: CTX-<SLUG>
kind: context
title: <Human-readable label>
purpose: <controlled term>
status: active
---
```

Only create `activities/`, `artifacts/`, `decisions/`, `evidence/`,
`references/` **if real content exists** - never seed empty sub-trees
speculatively (ADR-0029 Q5 / ADR-0033).

## Step 4 - Run the migration script (agent-operated mechanics)

Run from the **target harness repo root**:

```
.venv/bin/python mddocs/scripts/migrate-projects.py --source <prior-root-or-projects-dir> \
    --mode preserve [--exclude <glob>] [--report <path>] [--yes]
```

Use the target `.venv/bin/python` (created at adoption or by
`mddocs/scripts/setup/python-env.sh`); the script imports PyYAML and a bare
system `python3` may not have it.

`--source` accepts a prior harness root containing `mddocs/projects/`
(current layout) or `projects/` (legacy), or a direct `projects/` directory. The
destination is this harness (`mddocs/projects/`); there is no `--destination`
flag. The source is read-only; the script refuses a source/destination overlap.

If the harness is being created now, the one-shot initial-adoption form is
`--migrate-projects <dir>` on `adopt.sh` (validated pass-through; source shown in
the target confirmation; Flow A only - cannot be combined with `--flow rehome` or
`--regen`) or on `export-framework.sh` directly (the `.01` suffix is appended to
the BASE target; do not pass an already-suffixed path). After a harness already
exists, run this skill in-place in the `.01` harness.

Dry-run first (writes the coverage/preflight report with `--report`), then
`--yes`. Preserve import (ADR-0049):

- **Preflights full coverage:** lists contexts, every file with tracked /
  local-only counts, excluded/ignored paths, nested Git repositories and
  symlinks (explicitly excluded, not copied per ADR-0006/ADR-0042), and
  uncovered top-level paths. Uncovered paths are preserved in place as unscoped
  content and recorded as advisory, not blocking.
- **Repairs minimally:** only writes a context `index.md` when a semantic
  ADR-0031 field is missing; all other files copy byte-for-byte; stable
  `CTX-*` IDs are preserved; malformed YAML fails closed. Binary/image/session
  DB artifacts are opaque SHA-256-verified copies (no OCR or per-file review).
- **Reports framework-doc gates as advisory:** metadata vocabulary, redirect
  contract, em-dash, project/management links and anchors, nav targets,
  non-secret privacy patterns, and assurance-manifest mismatches are counted
  in the ledger/report, not blocking. Only **secrets/credentials/CUI** block;
  surface exact path/line and exclude or redact before apply.
- **Link policy:** links inside `mddocs/projects/` stay unchanged; links into
  the `mddocs/` management plane may be suggested for relinking (opt-in
  `--relink-mddocs`); references outside `mddocs/` (customer code, external
  URLs, host paths) are opaque and not verified or rewritten.
- **Records provenance:** writes `mddocs/projects/migration-manifest.yaml` plus
  compact per-context `migration.manifest.yaml` sidecars (file count, context
  source-snapshot SHA-256, index-repair summary; no per-file hash map by
  default; copy-time verification still hashes every file). Per-file hashes are
  opt-in with `--record-file-hashes`. This is the durable "previously migrated"
  marker; it is provenance, not ADR-0044 certification.
- **Merges, does not replace:** existing destination contexts and nav are
  preserved; registry rows and nav labels come from frontmatter `id`, `title`,
  `purpose`, `status`; stale source project-nav targets are pruned; the old
  project nav/`SUMMARY.md` subtree (including sub-pages) is merged into the
  Projects Plane node; `SUMMARY.md` is regenerated via `generate-summary.py`.

Exit `0` means success; exit `1` means error, blocking error/finding, or
unresolved recovery holds.

## Step 5 - Review + gate (no bench session)

- This is a documentation-plane operation, not a feature task. No `.02+` bench,
  no "open a session in `.NN`" ceremony.
- `docs-reviewer` still applies to any branch that touches `.md` files (runs
  `typos`).
- HIL gives LGTM on the diff/branch directly.

## Step 6 - Validate + register + close

- `validate-docs.sh` (reconcile + links + nav sync + mdbook build). Project-plane
  content is excluded from the management-plane metadata/link/privacy gates;
  project findings live in the migration report/ledger as advisory.
- Confirm the repository-level boundary: no customer Git repository/source tree
  copied as a nested repo, no secrets/credentials/CUI, no generated build
  output. Project activity artifacts are expected and preserved.
- Confirm `mddocs/projects/migration-manifest.yaml` and the compact context
  sidecars record the migration, snapshot digests, and advisory counts.
- Commit (`[AC-NNNN]` or `[CTX-<SLUG>]`), push, advance the PR.

## Additive recovery (already-populated adopter release)

Fresh adoption only carries whole contexts. A **second** migration into an
already-populated adopter release cannot add **missing files** inside an existing
context - the `adopt` flow leaves an existing directory intact. Use the `recover`
mode for that. It copies missing files per file, pins source/target revisions,
and records a per-path **disposition contract** so genuine policy boundaries
escalate to the HIL rather than being guessed and refused at a category level.

```
.venv/bin/python mddocs/scripts/migrate-projects.py --source <prior-root> --mode recover \
    [--source-rev <rev>] [--target-rev <rev>] \
    [--exclude <glob>] [--hold <glob>] [--approve <path>] [--accept-dest <path>] \
    [--report <path>] [--yes]
```

Key rules for the judgment half:

- **Dispositions.** Each source path resolves to `verified copy` | `already
  present` | `explicitly excluded` | `pending inspection` | `HIL decision
  required`. A held item carries its source path + revision, a concrete reason,
  the applicable rule (if any), a decision owner, and a way forward.
- **Escalate, do not guess (ADR-0043 D5).** A guardrail or constraint is never
  the basis for removing a legitimate artifact. Hold an item only for a distinct
  HIL decision or an explicit accepted disposition. On a hard boundary, report
  the item plus its proposed resolution to the HIL, and let independent approved
  items proceed.
- **Group only on identical evidence.** Distinct items are grouped only when the
  same evidence supports the same decision; never bundle unrelated items under a
  broad category label.
- **"Complete recovery" is a reserved term.** It applies only to a result in
  which every required path has a verified copy, a verified existing equivalent,
  or an explicit accepted disposition. Tracked and local-only scope are reported
  separately.
- **Verify, don't just link-check.** Confirm source/destination hashes for copied
  artifacts, and check representative downloads and runnable-tool references
  (not only sidebar / Markdown links) - a registry link can resolve while its
  target asset is absent.
- **Keep the four decisions distinguishable.** Policy intake, scope approval,
  content coverage, and merge approval are separate outcomes; the tool writes a
  report (with `--report`) that keeps them apart, and it never merges.

## Assurance / certification (recover mode)

Per ADR-0044, a certified, content-unchanged context is a **trusted bundle** that
moves as-is in `recover` mode, while anything uncertified or changed is surfaced
to the HIL. Preserve import (ADR-0049) records provenance in the migration
ledger/sidecars and does **not** treat this as certification or ask for per-file
assurance review:

- **Trusted bundle.** A source path is trusted when the context `index.md` has an
  `assurance` block with `verification: verified|reviewed` and a `reviewed_by` of
  `docs-reviewer` / `security-reviewer` / `HIL`, **and** the path's sha256 matches
  the context `assurance.manifest.yaml`. Such a path is brought over without a
  decision.
- **Verify before trust.** A path with no `assurance`, `verification:
  not-verified`, `security_scan: not-scanned`, or a hash mismatch against the
  manifest is **not trusted** - surface it to the HIL with a concrete reason,
  rule, owner, and way forward.
- **Control inheritance does not carry over a change.** A content change
  invalidates the certification (hash mismatch) and forces re-verification.
- **Hybrid backfill.** Existing contexts can be certified once via the tool's
  `--certify-bundle` pass (HIL-signed), which writes the per-path manifest and
  stamps the `assurance` block, so future migrations inherit the bundle.

The `assurance` contract is defined in `mddocs/scripts/metadata-standard.md`
section 11. The customer's canonical source repo stays out of scope (ADR-0042
D1); this governs the curated reference / artifact content about a context.

## Gotchas

- **Never** copy a customer Git repository/source tree, secrets, credentials,
  CUI, or generated build output. Nested Git repositories and symlinks are
  excluded mechanically; preserve mode scans planned text for secret patterns
  (only secrets/credentials/CUI block). Project activity code/patches/
  dashboards/snapshots/session DBs are expected project artifacts.
- Old project sub-documents are copied verbatim. Legacy `document_type` /
  `category`, em-dashes, broken project links, non-secret identifiers, nav
  issues, and assurance mismatches are **advisory** in preserve mode and are
  counted in the migration ledger/report. Do not force per-file remediation.
- Uncovered top-level paths are preserved in place as unscoped content and
  recorded as advisory (use `--exclude` only if the HIL wants to drop them).
- Link references outside `mddocs/` are opaque and not verified/rewritten;
  links into `mddocs/` may be relinked from redirect stubs only with
  `--relink-mddocs`.
- Preserve provenance lives in `mddocs/projects/migration-manifest.yaml` and
  compact per-context `migration.manifest.yaml` snapshot summaries (no per-file
  hash map unless `--record-file-hashes` is passed); it is not ADR-0044
  certification.
- Don't leave two `primary: true` copies of a doc - use the `primary: false` +
  `redirect` compat stub for any legacy/duplicate location (metadata-standard
  §5.1).
- Don't edit `SUMMARY.md` by hand; the `nav.yaml` manifest + `generate-summary.py`
  (SH-0054) own it.

## Reference

- [`migrate-projects.py` (SH-0055)](../../../mddocs/scripts/migrate-projects.md)
- [Adopt a Project Context](../../../mddocs/management/reference/adoption/adopt-project-context.md)
- [Projects Plane](../../../mddocs/projects/index.md) - context grammar + boundary
- [ADR-0031](../../../mddocs/management/governance/decisions/adr-0031-project-contexts-ctx-identifiers.md)
- [ADR-0033](../../../mddocs/management/governance/decisions/adr-0033-project-context-adoption-q5-seeding.md)
