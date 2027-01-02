---
id: SH-0055-doc
document_type: script-docs
status: active
lifecycle: active
title: Project context migration tool (script docs)
domain: Management
category: Operations
process: project-context-migration
owner: docs-engineer
allowed_in_adopter_repos: true
related:
  paths:
    - migrate-projects.py
    - ../projects/index.md
    - ../nav.yaml
    - ../management/reference/adoption/adopt-project-context.md
    - ../management/governance/decisions/adr-0049-project-plane-preserve-import-and-reference-policy.md
---

# migrate-projects.py - Project Context Migration

`migrate-projects.py` carries a prior harness's `projects/<context>/`
documentation into this harness's `projects/` plane at a fresh adoption
(ADR-0029 Q5), and rewires the navigation. It is the deterministic mechanics of
the
[Adopt a Project Context](../management/reference/adoption/adopt-project-context.md)
runbook - a documentation-plane operation, not a feature-task flow.

## Primary entry point: the skill (agent activity)

Carrying project contexts is an **agent activity**, not a manual HIL script run.
In the target harness, the HIL asks the lead-engineer to run the
[`ac-project-context-migration`](../../.agents/skills/ac-project-context-migration/SKILL.md)
skill against the prior harness. The skill owns the judgment half (one HIL scope
approval, CTX slug, review/gate); `migrate-projects.py` is its deterministic
mechanics. Normal bulk imports use preserve mode (`--mode preserve`, ADR-0049).

- **Destination is implicit.** The script targets the harness repo that contains
  it: `<target-harness>/mddocs/projects/` and `<target-harness>/mddocs/nav.yaml`.
  There is **no `--destination` flag**. Run the copy in the **target** harness,
  never the prior harness's copy.
- **Run from the target harness root:**
  `.venv/bin/python mddocs/scripts/migrate-projects.py --source ../prior-harness ...`.
  The script imports PyYAML; use the target `.venv` (created at adoption or via
  `mddocs/scripts/setup/python-env.sh`) rather than an unprovisioned system
  `python3`. `--source` is the read-only prior harness (or its `projects/` dir);
  source and destination must not overlap.
- **Dry-run first.** The default prints the plan; `--report <path>` writes the
  coverage and preflight report; `--yes` applies.

> **Boundary (ADR-0049).** The customer-source boundary is repository-level: a
> customer Git repository/checkout (a nested Git repo in `.00`) stays out of the
> harness repo and is excluded, never copied. Project-context documentation and
> activity artifacts (scripts, patches, dashboards, investigation snapshots,
> images, session databases) are project knowledge and copy as-is under preserve
> import. Secrets/credentials/CUI are always excluded. The harness does not
> verify or rewrite references outside `mddocs/`.

## Usage (CLI mechanics)

```
# Preserve/raw project import (recommended; ADR-0049) - from the TARGET root
.venv/bin/python mddocs/scripts/migrate-projects.py --source <dir> --mode preserve \
    [--relink-mddocs] [--record-file-hashes] [--exclude <glob>] \
    [--report <path>] [--yes]

# Strict fresh adoption (legacy curated mode; default when --mode omitted)
.venv/bin/python mddocs/scripts/migrate-projects.py --source <dir> \
    [--exclude <glob>] [--report <path>] [--yes]

# Additive recovery into an already-populated adopter release
.venv/bin/python mddocs/scripts/migrate-projects.py --source <dir> --mode recover \
    [--source-rev <rev>] [--target-rev <rev>] \
    [--exclude <glob>] [--hold <glob>] [--approve <path>] [--accept-dest <path>] \
    [--report <path>] [--yes]

# Hybrid backfill: certify a known-good destination bundle (ADR-0044)
.venv/bin/python mddocs/scripts/migrate-projects.py --source <dir> --mode recover \
    --certify-bundle [--assurance-verification <v>] [--certified-by <who>] \
    [--security-scan <s>] [--review-ref <ref>] [--provenance-ticket <AC-XXXX>] --yes
```

- `--source <dir>` - prior harness root containing `mddocs/projects/` (current
  layout) or `projects/` (legacy layout), or directly a `projects/` directory.
  The source tree is **read-only** and is never written. The script refuses a
  source that overlaps the destination projects plane (same path, or one inside
  the other). There is no `--destination`: the destination is this harness
  (`<target-harness>/mddocs/projects/`), resolved from the script's location.
- `--mode <m>` - `preserve` (recommended raw project import, ADR-0049), `adopt`
  (strict legacy fresh adoption, default when omitted), or `recover` (additive
  recovery). `export-framework.sh --migrate-projects` and `adopt.sh
  --migrate-projects` select preserve mode.
- `--relink-mddocs` - preserve-mode opt-in: rewrite project-doc links that point
  at management-plane redirect stubs under `mddocs/` to their canonical
  targets. Default off; project content is otherwise byte-for-byte.
- `--record-file-hashes` - preserve-mode opt-in: write per-file
  `source_sha256`/`destination_sha256` entries into each context's
  `migration.manifest.yaml`. Default off; provenance keeps compact snapshot
  digests only, while copy-time verification still hashes every copied file.
- `--yes` - apply the changes. Without it, the tool is a **dry run** (shows what
  would change, writes nothing).
- `--source-rev` / `--target-rev` - pin the source and target revisions
  (`recover`/`preserve` mode; default is git `HEAD` of each side, else
  `unversioned`).
- `--exclude <glob>` - exclude a source path from scope (all modes, repeatable).
  In preserve mode, uncovered non-context paths are otherwise preserved as
  unscoped content and recorded advisory. `adopt.sh --migrate-exclude <glob>` /
  `export-framework.sh --migrate-exclude <glob>` pass this through during fresh
  adoption (source-relative; requires `--migrate-projects`). Excluding drops the
  path from the import; it is not a false-positive secret waiver.
- `--hold <glob>` - hold a source path for pending inspection (`recover` mode,
  repeatable).
- `--approve <path>` - accept a held / differing source path so its source is
  copied (`recover` mode, repeatable).
- `--accept-dest <path>` - accept a differing destination as authoritative
  (`recover` mode, repeatable).
- `--report <path>` - write a migration or recovery report (markdown) to a file
  (adopt + recover). In `adopt`, the coverage/preflight report is written in
  dry-run too, including when preflight blocks the apply.
- `--certify-bundle` - hybrid backfill: write the per-path assurance manifest
  and stamp the `assurance` block onto the destination bundle (ADR-0044 D4),
  marking a known-good set as a trusted bundle.
- `--assurance-verification` / `--certified-by` / `--security-scan` /
  `--review-ref` / `--provenance-ticket` - the assurance values used by
  `--certify-bundle` (defaults: `verified` / `HIL` / `clean` / `manual-certify`
  / none). Only `docs-reviewer` / `security-reviewer` / `HIL` verdicts are a
  framework trust anchor (ADR-0044 D5).

## What it does (strict adopt flow)

The legacy `adopt` mode keeps the strict framework-document gates below. For
normal bulk imports use preserve mode.

1. **Resolve and guard the source.** Accept a current-layout harness root
   (`mddocs/projects/`), a legacy root (`projects/`), or a direct `projects/`
   directory. Verify source and destination do not overlap; the source is only
   read.
2. **Preflight the full coverage inventory (nothing skipped silently).** List
   contexts (directories with `index.md`), every file planned for copy with
   tracked/local-only counts, excluded/ignored paths, nested Git repositories
   and symlinks (explicitly excluded, not copied - ADR-0006/ADR-0042), and
   uncovered top-level files or directories without `index.md`. Uncovered paths
   block until the HIL adds a context index or explicitly excludes them with
   `--exclude`. `--report <path>` writes this inventory (including on dry-run).
3. **Plan safe frontmatter repair.** Repair `<context>/index.md` to the
   ADR-0031 contract (`schema_version`, `id: CTX-<SLUG>`, `kind: context`,
   `title`, `purpose`, `status`) only when a semantic field is missing; a
   compliant file is copied byte-for-byte. Existing stable `CTX-*` IDs are
   preserved (a directory-slug mismatch is a warning, not an overwrite).
   Malformed YAML fails closed without rewriting or losing fields. Any
   `assurance.manifest.yaml` hash mismatch caused by an index change is surfaced
   as a blocking finding (ADR-0044 D3 - re-verify, do not inherit control).
4. **Copy with hash verification.** Copy all ordinary context files and assets
   (including local-only files) into `mddocs/projects/<context>/`; verify source
   and destination hashes. Existing destination contexts are left intact and
   repaired safely in place; use `recover` mode to add missing files inside
   them.
5. **Run destination-gate preflight before writing.** Check every planned
   document for: `document_type` / `category` vocabulary (`metadata-standard`
   sections 2/5), `primary: true` + `redirect` conflict, em-dash (no-em-dash
   rule), broken relative links and anchors (code fences and inline code are
   ignored, `.html` resolves to `.md`), high-signal privacy/secret patterns
   (the `check-privacy.sh` class plus private keys/tokens), nav targets, and
   assurance manifest hashes. Blocking findings leave the target unchanged
   (transactional preflight). Fix the findings, exclude an intentional legacy
   path with `--exclude` where appropriate, or surface to the HIL.
6. **Merge and register.** Merge source contexts with any existing destination
   contexts in `projects/index.md` -> "Current contexts" (rows use the
   frontmatter `id`, `title`, `purpose`, `status`, never directory-derived
   guesses). Merge the Projects Plane nav with existing destination nav and the
   old project nav/`SUMMARY.md` subtree (including project sub-pages), then
   regenerate `SUMMARY.md` via `generate-summary.py` (SH-0054). Management-plane
   nav is preserved.

Exit codes: `0` ok, `1` error / blocking preflight findings / unresolved
recovery. Run the docs gates after applying (`validate-docs.sh`).
Regression tests: `tests/test_migrate_projects.py` (preserve + adopt + recover).

## Preserve / raw project import (ADR-0049)

Normal bulk migration uses `--mode preserve` (selected by `adopt.sh
--migrate-projects` and `export-framework.sh --migrate-projects`):

1. **Structural gates block:** source validation, overlap guard, path
   containment, symlink/nested-Git-repo exclusion, minimal ADR-0031 context
   `index.md` repair (malformed YAML fails closed; stable CTX IDs preserved), and
   registry/nav merge.
2. **Copy byte-for-byte with SHA-256 verification:** all project context files,
   assets, images, binaries, and session databases copy as opaque artifacts (no
   OCR or per-file provenance review). Uncovered top-level files/directories are
   preserved in place as unscoped content and recorded advisory.
3. **Advisory framework gates:** metadata vocabulary, redirect contract,
   em-dash, project/management links and anchors, stale nav targets, non-secret
   privacy patterns, and assurance manifest mismatches are counted as advisory
   findings, never blockers. Stale source project-nav targets are pruned so
   generated nav stays valid.
4. **Only secrets/credentials/CUI block:** exact path/line is reported; exclude
   or redact before apply (target unchanged until resolved).
5. **Reference policy:** links resolving inside `mddocs/projects/` stay
   unchanged; links resolving into the `mddocs/` management plane may be
   verified and suggested for relinking (`--relink-mddocs` opts in to rewriting
   redirect stubs); references resolving outside `mddocs/` are opaque and are
   not verified, rewritten, or counted as broken.
6. **Provenance:** apply writes `mddocs/projects/migration-manifest.yaml` (top-
   level append-only ledger: migration id, source root/revision/snapshot,
   compact context records with per-context snapshot digest, unscoped/excluded
   paths, advisory counts) plus compact
   `mddocs/projects/<context>/migration.manifest.yaml` sidecars (file count,
   source snapshot SHA-256, index-repair summary; no per-file hash map by
   default). Per-file hashes are opt-in with `--record-file-hashes`. Existing
   destination contexts are left intact; prior migration entries are detected
   and reported. Provenance is not ADR-0044 certification.

`validate-docs.sh` runs management-plane metadata/link/privacy gates with
project-context content excluded (ADR-0049); `mddocs/projects/index.md` and
generated nav remain checked.

## Additive recovery mode

The `adopt` flow only carries whole contexts into a **fresh** harness. A second
migration into an already-populated adopter release cannot add **missing files**
inside an existing context (the `adopt` flow leaves an existing directory intact)
- see the sanitized field report archived at tag
`archive/fix-friction-on-project-upgrades` (`ab7b380`),
"Improvement opportunity for additive recovery of existing project contexts".

`--mode recover` is that additive recovery: it copies missing files **inside** an
already-existing project context, per file, and records a machine-checked
**disposition contract** for every source path so genuine policy boundaries
escalate to the HIL (ADR-0043 D5) instead of being guessed and refused at a
category level.

What it does:

1. **Pins source and target revisions** (`--source-rev` / `--target-rev`,
   default git `HEAD`).
2. **Inventories the approved scope before writing**, reporting each source path
   as already present, missing, or changed at the same destination path.
3. **Copies missing in-scope files** (`verified copy`), verifying the source and
   destination hashes, and keeps the current destination authoritative for newer
   same-path work.
4. **Records a disposition per source path** - one of `verified copy` |
   `already present` | `explicitly excluded` | `pending inspection` |
   `HIL decision required`. A held item carries its source path + revision, a
   concrete reason, the applicable rule (if any), a decision owner, and a way
   forward.
5. **Checks representative downloads and runnable-tool references** (asset links
   that resolve to a target file, not just sidebar / Markdown links) and reports
   any referenced asset absent at the destination.
6. **Reports policy intake, scope approval, content coverage, and merge approval
   as distinguishable outcomes**, and reserves **complete recovery** for a result
   in which every required path has a verified copy, a verified existing
   equivalent, or an explicit accepted disposition. Tracked and local-only scope
   are reported separately.

**Disposition contract.**

| Disposition | Meaning | Held? |
|---|---|---|
| `verified copy` | Source file copied to the destination; hashes verified. | no |
| `already present` | Identical content (or an `--accept-dest` destination) already at the destination. | no |
| `explicitly excluded` | Excluded from the approved scope (`--exclude`, or a nested/repository boundary). | no |
| `pending inspection` | Held pending format/content inspection (`--hold`); needs targeted review. | yes |
| `HIL decision required` | Held for a distinct HIL decision (e.g. a same-path destination differs); proposed resolution is reported. | yes |

**Escalate-to-HIL rule.** Per ADR-0043 D5, a guardrail or constraint is never the
basis for removing a legitimate artifact. Items are held only for a distinct HIL
decision or an explicit accepted disposition, and on a hard boundary the item
plus its proposed resolution is reported to the HIL. **Independent approved items
proceed** even while other items are held - a held item does not block the
recovery of the rest.

**Grouping.** Distinct items are grouped only when the same evidence supports the
same decision; unrelated items are never bundled under one broad category label.

**Completeness.** "Complete recovery" is reserved for a result in which no
required path is left without a verified copy, a verified existing equivalent, or
an explicit accepted disposition. Holds keep the recovery incomplete until
resolved (via `--approve` to take the source, or `--accept-dest` to keep the
destination).

> **Boundary.** As with `adopt`, the recover flow moves harness-owned
> documentation about a context only. Customer work product and nested
> repositories stay in their own repo (ADR-0006 / ADR-0042); a nested Git
> repository is reported as `explicitly excluded`, not copied.

## Assurance / certification (verify-before-trust)

Per ADR-0044, a certified, content-unchanged project context is treated as a
**trusted bundle** and moves as-is, without re-adjudicating every item, while
anything uncertified or changed is surfaced to the HIL (verify-before-trust).

- **Trusted bundle.** A source path is trusted when the context `index.md`
  carries an `assurance` block with `verification: verified|reviewed` and a
  `reviewed_by` of `docs-reviewer` / `security-reviewer` / `HIL`, **and** the
  path's sha256 matches the context's `assurance.manifest.yaml`. Such a path is
  reported/kept as `verified copy` / `already present` without a decision.
- **Verify-before-trust.** A path with no `assurance`, `verification:
  not-verified`, `security_scan: not-scanned`, or a hash that does not match the
  manifest is **not trusted** - it follows the disposition contract and is
  surfaced to the HIL.
- **Control inheritance does not carry over a change.** If the content hash no
  longer matches the manifest, the certification is invalidated and the item is
  re-verified.

The `assurance` field contract and vocabulary are in
[`metadata-standard.md`](metadata-standard.md) section 11. The customer's
canonical source repo stays out of scope (ADR-0042 D1); this contract governs the
curated reference / artifact content about a context.

## Test / validate in a scratch adoption

Dry-run by default, so you can validate the mechanics without touching the repo:

1. **Build a small fixture source:**
   ```sh
   mkdir -p /tmp/prior/projects/acme-project/activities/ac-9001-foo
   cat > /tmp/prior/projects/acme-project/index.md <<'EOF'
   ---
   schema_version: "1.0"
   id: CTX-acme-project
   kind: context
   title: Acme Project
   purpose: customer-engineering
   status: active
   ---

   # Acme Project
   EOF
   ```
2. **Dry-run** (no writes):
   ```sh
   .venv/bin/python mddocs/scripts/migrate-projects.py --source /tmp/prior --mode preserve \
     --report /tmp/prior-adopt-report.md
   ```
   Expect it to report `[copy]`, `[repair]`, `[registry]`, `[nav]`, preflight
   findings if any, and stop before writing. The source can also be a
   current-layout harness root containing `mddocs/projects/`.
3. **Apply in a scratch checkout:**
   ```sh
   .venv/bin/python mddocs/scripts/migrate-projects.py --source /tmp/prior --mode preserve --yes
   ```
4. **Verify:**
   ```sh
   bash mddocs/scripts/validate-docs.sh
   ```
   Expect `ALL GATES PASS`, and `projects/index.md` -> *Current contexts* plus the
   Projects Plane node of `nav.yaml` now list the context (with frontmatter
   labels and any project sub-pages merged).

**End-to-end via adoption** (Flow A `--migrate-projects` on `adopt.sh` or
`export-framework.sh`; `--target` is the BASE project name and the `.01` suffix is
appended):
```sh
# Recommended: adopt.sh validates the source, provisions env/adapter/.00, cleans up
mddocs/scripts/setup/adopt.sh --target /tmp/adopt \
  --slug ACME --migrate-projects /tmp/prior --yes
# Or directly via export-framework.sh (same pass-through):
mddocs/scripts/export-framework.sh --flow empty --target /tmp/adopt \
  --slug ACME --migrate-projects /tmp/prior --yes
# then validate in the created `.01` layer:
cd /tmp/adopt.01 && bash mddocs/scripts/validate-docs.sh
```

`--migrate-projects` accepts the same source shapes as `--source`: a harness
root with `mddocs/projects/` or `projects/`, or a direct `projects/` directory.
`adopt.sh` accepts it as a validated pass-through (Flow A only; source existence
and shape are checked before mutation, and the source is shown in the target
confirmation for acknowledgment; it cannot be combined with `--flow rehome` or
`--regen`). After `adopt.sh` has created the harness, the
`ac-project-context-migration` skill can also be used inside that harness (no
re-adoption). Do not pass an already-suffixed base target (e.g. `my-project.01`
-> `my-project.01.01`); pass the base (`my-project`) so the created `.01` layer
is `my-project.01`.

## See also

- [`generate-summary.py`](generate-summary.md) (SH-0054) - renders the nav from
  `nav.yaml`.
- [`ac-project-context-migration`](../../.agents/skills/ac-project-context-migration/SKILL.md)
  - the primary entry point (agent activity): judgment half + operator of this
    script.
