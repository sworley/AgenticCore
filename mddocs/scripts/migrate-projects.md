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
---

# migrate-projects.py - Project Context Migration

`migrate-projects.py` carries a prior harness's `projects/<context>/`
documentation into this harness's `projects/` plane at a fresh adoption
(ADR-0029 Q5), and rewires the navigation. It is the deterministic mechanics of
the
[Adopt a Project Context](../management/reference/adoption/adopt-project-context.md)
runbook - a documentation-plane operation, not a feature-task flow.

> **Boundary.** It migrates **harness-owned documentation about** a context. It
> never copies customer work product (source, customer repo, secrets) - that
> stays in the customer's own repo (ADR-0006 / ADR-0042). Boundary classification
> is a HIL decision made before running the script.

## Usage

```
# Fresh adoption (default)
python3 mddocs/scripts/migrate-projects.py --source <dir> [--yes]

# Additive recovery into an already-populated adopter release
python3 mddocs/scripts/migrate-projects.py --source <dir> --mode recover \
    [--source-rev <rev>] [--target-rev <rev>] \
    [--exclude <glob>] [--hold <glob>] [--approve <path>] [--accept-dest <path>] \
    [--report <path>] [--yes]

# Hybrid backfill: certify a known-good destination bundle (ADR-0044)
python3 mddocs/scripts/migrate-projects.py --source <dir> --mode recover \
    --certify-bundle [--assurance-verification <v>] [--certified-by <who>] \
    [--security-scan <s>] [--review-ref <ref>] [--provenance-ticket <AC-XXXX>] --yes
```

- `--source <dir>` - prior harness root (`<dir>/projects/`) or directly a
  `projects/` directory.
- `--mode <m>` - `adopt` (default, fresh adoption) or `recover` (additive
  recovery). See [Additive recovery mode](#additive-recovery-mode).
- `--yes` - apply the changes. Without it, the tool is a **dry run** (shows what
  would change, writes nothing).
- `--source-rev` / `--target-rev` - pin the source and target revisions
  (`recover` mode; default is git `HEAD` of each side, else `unversioned`).
- `--exclude <glob>` - exclude a source path from the approved scope
  (`recover` mode, repeatable).
- `--hold <glob>` - hold a source path for pending inspection (`recover` mode,
  repeatable).
- `--approve <path>` - accept a held / differing source path so its source is
  copied (`recover` mode, repeatable).
- `--accept-dest <path>` - accept a differing destination as authoritative
  (`recover` mode, repeatable).
- `--report <path>` - write a recovery report (markdown) to a file
  (`recover` mode).
- `--certify-bundle` - hybrid backfill: write the per-path assurance manifest
  and stamp the `assurance` block onto the destination bundle (ADR-0044 D4),
  marking a known-good set as a trusted bundle.
- `--assurance-verification` / `--certified-by` / `--security-scan` /
  `--review-ref` / `--provenance-ticket` - the assurance values used by
  `--certify-bundle` (defaults: `verified` / `HIL` / `clean` / `manual-certify`
  / none). Only `docs-reviewer` / `security-reviewer` / `HIL` verdicts are a
  framework trust anchor (ADR-0044 D5).

## What it does (per context)

1. **Copy** the source `projects/<context>/` into `mddocs/projects/`
   (idempotent - an existing context is left intact).
2. **Repair** `<context>/index.md` front-matter to the ADR-0031 contract
   (`schema_version`, `id: CTX-<slug>`, `kind: context`, `title`, `purpose`,
   `status`), fail-closed if it cannot.
3. **Register** the context in `projects/index.md` -> "Current contexts".
4. **Wire** the context into the Projects Plane node of `mddocs/nav.yaml` and
   regenerate `SUMMARY.md` via `generate-summary.py` (SH-0054).
5. **Verify** links across the migrated set.

Exit codes: `0` ok, `1` error / unresolved. Run the docs gates after applying
(`validate-docs.sh`).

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
   python3 mddocs/scripts/migrate-projects.py --source /tmp/prior
   ```
   Expect it to report `[copy]`, `[repair]`, `[registry]`, `[nav]`, `[links]`, and
   stop before writing.
3. **Apply in a scratch checkout:**
   ```sh
   python3 mddocs/scripts/migrate-projects.py --source /tmp/prior --yes
   ```
4. **Verify:**
   ```sh
   bash mddocs/scripts/validate-docs.sh
   ```
   Expect `ALL GATES PASS`, and `projects/index.md` -> *Current contexts* plus the
   Projects Plane node of `nav.yaml` now list the context.

**End-to-end via adoption** (Flow A, `--migrate-projects`; the `.01` suffix is
appended to `--target`):
```sh
mddocs/scripts/export-framework.sh --flow empty --target /tmp/adopt \
  --slug ACME --migrate-projects /tmp/prior --yes
# then validate in the created `.01` layer:
cd /tmp/adopt.01 && bash mddocs/scripts/validate-docs.sh
```

## See also

- [`generate-summary.py`](generate-summary.md) (SH-0054) - renders the nav from
  `nav.yaml`.
- [`ac-project-context-migration`](../../.agents/skills/ac-project-context-migration/SKILL.md)
  - the HIL/judgment half of carrying contexts in.
