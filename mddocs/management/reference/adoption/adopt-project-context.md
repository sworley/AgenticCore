---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Reference
purpose: Adopt a project context into the harness
---

# Adopt a Project Context

**Purpose:** Bring an existing project's harness-owned documentation into the
`projects/<context>/` plane (ADR-0029 Q5) without routing it through the heavy
management feature-task ceremony. This is the **"seed a project context"**
operation - distinct from adopting the *framework* into a project's repo
([Bootstrap New Project](bootstrap-new-project.md)).

**Audience:** HIL (boundary decision + LGTM), lead-engineer (coordinates),
docs-engineer (executes), docs-reviewer (gate).

**Governing decision:** [ADR-0033: Project Context Adoption / Q5 Seeding](../../governance/decisions/adr-0033-project-context-adoption-q5-seeding.md)

---

> **Batch migration (agent activity).** This runbook is the single-context,
> HIL-directed operation. To carry **multiple** existing contexts, or any
> context from a prior harness into a fresh or already-adopted harness, the HIL
> asks the lead-engineer to run the
> [`ac-project-context-migration`](../../../../.agents/skills/ac-project-context-migration/SKILL.md)
> skill (one HIL scope approval in Step 0, per ADR-0049). The skill owns the
> judgment half and invokes
> [`migrate-projects.py`](../../../scripts/migrate-projects.md) (SH-0055) in
> **preserve/raw project-import mode** (`--mode preserve`) for deterministic
> coverage + byte-for-byte hash-verified copy + minimal context-index repair +
> registry/nav merge + compact migration provenance
> (`mddocs/projects/migration-manifest.yaml` plus per-context
> `migration.manifest.yaml` snapshot summaries; per-file hashes opt-in).
> Framework-doc metadata,
> link, em-dash, nav, and non-secret privacy findings are advisory counts; only
> secrets/credentials/CUI block. The HIL does not run the script by hand.
> `--source` accepts a prior harness root with `mddocs/projects/` or `projects/`,
> or a direct `projects/` directory; the source is read-only, and the destination
> is implicit (the harness containing the script; no `--destination` flag).
> Use `--report <path>` for the migration report.

> **Additive recovery into an already-populated release.** A second migration
> cannot add **missing files** inside an existing context with the fresh-adoption
> flow (it leaves an existing directory intact). Use the skill's `recover` mode
> (`migrate-projects.py --mode recover`) for that. It copies missing files per
> file, pins source/target revisions, and records a per-path **disposition**
> (`verified copy` | `already present` | `explicitly excluded` | `pending
> inspection` | `HIL decision required`). Per ADR-0043 D5, a guardrail is never
> the basis for
> removing a legitimate artifact: held items escalate to the HIL with a proposed
> resolution, and independent approved items proceed. Group items only when the
> same evidence supports the same decision, and reserve **complete recovery** for
> a result in which every required path is resolved. Keep policy intake, scope
> approval, content coverage, and merge approval distinguishable. Per ADR-0044, a
> **certified + content-unchanged** context moves as a **trusted bundle** without
> re-adjudicating every item, while uncertified or changed content is
> verify-before-trust (surfaced to the HIL).

---

## When to use this

Use this when you have **existing project documentation** you want the harness to
own *about* a work context - a customer engagement, COE, AI Accelerator, or other
managed effort - and you're moving it into `projects/<context>/`.

Do **not** use this to:

- Adopt the **framework** into a project's repo. That is
  [Bootstrap New Project](bootstrap-new-project.md) (`export-framework.sh`,
  `--flow empty|rehome`). If you're adopting the framework into an existing
  customer repo *and* seeding its docs, **compose the two** - run the framework
  adoption first, then this runbook.
- Copy a **customer Git repository/checkout**. Customer source repositories stay
  in the customer's own Git repo (cloned under `.00`, gitignored by `.01` -
  ADR-0006, ADR-0028) and nested Git repos are mechanically excluded. Project
  activity artifacts (scripts, patches, dashboards, investigation snapshots,
  images, session DBs) are project knowledge and copy as-is under preserve
  import (ADR-0049).

## Step 0 - One HIL scope approval (ADR-0049)

Before anything moves, the HIL approves the import **scope** once. This is not a
per-file ownership or provenance exercise.

| Content is... | Goes to | Nope, it stays... |
|---|---|---|
| **Project-context documentation and activity artifacts** (indexes, activities, artifacts, decisions, evidence, references, scripts, patches, dashboards, snapshots, images, session DBs) | `projects/<context>/` | - |
| **Customer source repository/checkout** (a nested Git repo in `.00`) | the customer's own Git repo (in `.00`) | `.01` is gitignored; never copied as a nested repo (ADR-0006 / ADR-0042) |
| **Harness internals** (framework scripts, governance, runbooks, ADRs) | `management/` | - (unchanged) |

**Rule of thumb:** the boundary is **repository-level**, not file-type-level.
Project activity code snippets/patches/scripts are project artifacts and copy
as-is; the harness does not replace them with references by default. Secrets,
credentials, tokens, and CUI/classification-marked data never belong in any
plane and are the only blocking findings (ADR-0042 D6 / ADR-0016). References
outside `mddocs/` (customer code, external URLs, host paths) are HIL-owned and
are not verified or rewritten by the harness.

## Step 1 - Confirm the source is `projects/`-eligible and `.00`-governed

If the docs currently live under `.00` (the HIL plane), moving them into the
harness repo is a **per-action HIL direction** - Invariant 7 forbids any agent
from modifying `.00` without an explicit, in-conversation HIL instruction naming
the action. This is **not a wall**; it's a control with an exact next step:

> An agent that is asked to move/copy `.00` content must state the control
> (Invariant 7) and the concrete next step (HIL per-action direction to seed
> `projects/<context>/` via this runbook), then wait for that direction - rather
> than refusing outright or improvising.

If the docs are **already tracked in the harness repo** on a branch, no `.00`
content is involved and you can proceed directly with `git mv`.

## Step 2 - Pick the `CTX` slug

Use the project's existing slug (see ADR-0014 / `bootstrap-new-project.md` slug
rules). The context `index.md` carries `id: CTX-<SLUG>` (uppercase slug).

## Step 3 - Create the context index (lead-engineer)

As a **management-plane documentation operation**, create the context directory
and its mandatory `index.md`:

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

Required structure (ADR-0031):
- `index.md` - **required**
- `activities/`, `artifacts/`, `decisions/`, `evidence/`, `references/` - **only
  if real content exists**; never seed empty sub-trees speculatively.

## Step 4 - Populate the sub-trees

Route to `docs-engineer` for the actual file moves:

1. **Tracked sources** → `git mv` into the destination sub-tree. Preserve history.
2. **Project activity artifacts** → preserve patches, scripts, dashboards,
   investigation snapshots, images, and references in place as project knowledge
   (ADR-0049). Preserve-mode bulk import copies them byte-for-byte; links outside
   `mddocs/` are not verified or rewritten by the harness.
3. **Activity records** → carry `source_ticket: AC-XXXX` (activities tie to `AC`
   tickets; the `ACT-` namespace is retired). Project-activity scripts carry
   `source_ticket` too (ADR-0043).
4. **Never** copy a customer Git repository/checkout as a nested repo, secrets,
   credentials, CUI/classification-marked data, or generated build output.
   Customer repositories stay in `.00`; preserve-mode bulk import records
   provenance in `projects/migration-manifest.yaml`.

## Step 5 - Review (docs-reviewer + HIL LGTM - no bench session)

- The docs-policy standing rules require `docs-reviewer` on any branch that
  creates/modifies `.md` files - invoke it (runs `typos`).
- **No `.02+` worker bench and no "open a session in `.NN` to review" ceremony is
  required for this.** This is a documentation-plane operation, not feature task
  work. The HIL reviews the **diff / branch** and gives LGTM directly, rather than
  being asked to open a client/session in a specific bench to inspect a push.
- The lead-engineer does **not** need to route this as Pattern A feature work with
  a full agentic-team bench review cycle.

## Step 6 - Register and close

- Add the context to `projects/index.md` → **Current contexts** (`CTX-<SLUG>`).
- Confirm the repository-level boundary holds: no customer Git repository/source
  checkout copied as a nested repo, no secrets/credentials/CUI, no generated
  build output, no duplicated authorities. Project activity artifacts are
  preserved.
- For bulk imports confirm `projects/migration-manifest.yaml` and per-context
  `migration.manifest.yaml` provenance exist.
- Commit (`[AC-NNNN]` or `[CTX-<SLUG>]`), push, and open/advance the PR for HIL
  acceptance.

## Why this is not a feature task

| | Feature/task work | Project-context seeding |
|---|---|---|
| **Flow** | Pattern A worker bench (`.02+`) | Management-plane documentation operation |
| **Where** | `.02+` bench, branched from `.01` | `.01` / docs branch |
| **Review** | docs-reviewer + agentic-team + HIL opens bench session | docs-reviewer verdict + HIL LGTM on the diff |
| **Owner** | bench-lead agent | HIL-directed, lead-engineer coordinates, docs-engineer executes |

## Related

- [Bootstrap New Project](bootstrap-new-project.md) - framework adoption (greenfield/brownfield); the repo-side prerequisite when adopting the framework into an existing project
- [Projects Plane](../../../projects/index.md) - the `projects/<context>/` contract and repository boundary
- [ADR-0031](../../governance/decisions/adr-0031-project-contexts-ctx-identifiers.md) - context contract and `CTX-` identity
- [ADR-0033](../../governance/decisions/adr-0033-project-context-adoption-q5-seeding.md) - the governing decision for this operation
- [ADR-0049](../../governance/decisions/adr-0049-project-plane-preserve-import-and-reference-policy.md) - preserve import, provenance ledger, and reference policy
