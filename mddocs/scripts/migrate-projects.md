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
python3 mddocs/scripts/migrate-projects.py --source <dir> [--yes]
```

- `--source <dir>` - prior harness root (`<dir>/projects/`) or directly a
  `projects/` directory.
- `--yes` - apply the changes. Without it, the tool is a **dry run** (shows what
  would change, writes nothing).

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
