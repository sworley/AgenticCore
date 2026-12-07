---
name: ac-project-context-migration
description: Migrate a prior harness's project contexts (projects/<context>/) into a freshly adopted harness. Decide which content is harness-owned documentation about a context vs customer work product (boundary/HIL), allocate the CTX slug, seed the context index, wire the projects plane nav, and run the migrate-projects.py script. Use when carrying projects/ content into a new harness or re-adopting existing contexts.
allowed_in_adopter_repos: true
document_type: reference
domain: Management
category: Operations
process: project-context-migration
---

# Project Context Migration

Carry a prior harness's `projects/<context>/` documentation into a freshly
adopted harness so the contexts, their docs, and the nav all come across. This is
the **judgment half**; the deterministic mechanics are
[`mddocs/scripts/migrate-projects.py`](../../../mddocs/scripts/migrate-projects.md)
(SH-0055).

> **Distinct from harness upgrade.** Project migration (projects plane) is not the
> ancestry-gated harness upgrade (management plane, `upgrade-check.sh`). It is a
> copy + rewire of `projects/` content only.

## Step 0 - Boundary classification (HIL decision, do first)

Decide what each piece of content **is** before anything moves. This is the
highest-friction step and the one that removes friction:

| Content is... | Goes to | Stays... |
|---|---|---|
| Harness-owned documentation **about** a context (index, activities, artifacts, decisions, evidence, references) | `projects/<context>/` | - |
| Customer work product (source, customer repo, tools) | the customer's own repo (`.00`) | never copied into the harness repo (ADR-0006 / ADR-0042) |
| Harness internals (framework scripts, governance, runbooks, ADRs) | `management/` | unchanged |

The harness repo versions *knowledge about* a context, not *the context's code*.
Reference customer source by path/commit SHA/links - never copy files in.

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

## Step 4 - Run the migration script

```
python3 mddocs/scripts/migrate-projects.py --source <prior-root> --yes
```

It copies each context, repairs the `index.md`, registers it in
`projects/index.md` -> "Current contexts", wires it into the Projects Plane node
of `nav.yaml`, and regenerates `SUMMARY.md`. Dry-run first, then `--yes`.

## Step 5 - Review + gate (no bench session)

- This is a documentation-plane operation, not a feature task. No `.02+` bench,
  no "open a session in `.NN`" ceremony.
- `docs-reviewer` still applies to any branch that touches `.md` files (runs
  `typos`).
- HIL gives LGTM on the diff/branch directly.

## Step 6 - Validate + register + close

- `validate-docs.sh` (reconcile + links + nav sync + mdbook build).
- Confirm the harness-repo boundary holds (no customer code, no secrets, no
  generated build output, no duplicated authorities).
- Commit (`[AC-NNNN]` or `[CTX-<SLUG>]`), push, advance the PR.

## Gotchas

- **Never** copy customer source/secrets/bulky/sensitive outputs.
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
