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
    - ../reference.architecture/adopt-project-context.md
---

# migrate-projects.py - Project Context Migration

`migrate-projects.py` carries a prior harness's `projects/<context>/`
documentation into this harness's `projects/` plane at a fresh adoption
(ADR-0029 Q5), and rewires the navigation. It is the deterministic mechanics of
the
[Adopt a Project Context](../reference.architecture/adopt-project-context.md)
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

## See also

- [`generate-summary.py`](generate-summary.md) (SH-0054) - renders the nav from
  `nav.yaml`.
- [`ac-project-context-migration`](../../.agents/skills/ac-project-context-migration/SKILL.md)
  - the HIL/judgment half of carrying contexts in.
