---
name: ac-nav
description: Add, move, retitle, or reorganize docs in the mdBook navigation sidebar. Decide where a doc belongs in the AgenticCore taxonomy, edit mddocs/nav.yaml (the source-of-truth manifest), regenerate + verify SUMMARY.md, and resolve curated-label vs file-H1 mismatches. Use whenever adding, relocating, or restructuring content under mddocs/ so the sidebar stays taxonomy-correct and in sync.
allowed_in_adopter_repos: true
document_type: reference
domain: Management
category: Operations
process: docs-navigation
---

# Navigation / Taxonomy Maintenance

The mdBook sidebar (`mddocs/SUMMARY.md`) is generated **entirely** from
`mddocs/nav.yaml` — there is no separate "navigation TOML"; `book.toml` is config
only. This repo makes `SUMMARY.md` a **rendered artifact** of `mddocs/nav.yaml` via
[`mddocs/scripts/generate-summary.py`](../../../mddocs/scripts/generate-summary.py)
(SH-0054). So:

> **Never edit `SUMMARY.md` by hand.** Edit `nav.yaml`, then run
> `python3 mddocs/scripts/generate-summary.py` to regenerate it, then
> `--check` to gate it.

## The nav tree

`nav.yaml` is an ordered list under `nav:`.

```yaml
schema: nav/v1
nav:
  - { prefix: true, path: index.md, title: Introduction }  # unnumbered top link
  - { heading: Documentation Planes }                      # part title (unclickable)
  - { path: management/index.md, title: Management Plane,
      children: [ ... ] }                                  # numbered chapter, nested children
  - { prefix: true, path: AGENTICCORE_SPEC.md }
```

- `prefix: true` → unnumbered top-level link (introduction / front matter).
- `heading:` → a part-title separator (no page).
- `path:` → a page; `title:` is the **curated** sidebar label; `children:` nests.

## Placement rules (the taxonomy)

- **Planes.** `management/` = harness/framework knowledge (`.01`); `projects/`
  = portfolio of harness-owned docs *about* contexts (`.00`); customer work
  product is never copied into the harness repo (ADR-0006 / ADR-0042).
- **`reference.architecture/` is not its own plane.** Each page is folded under
  the management section it serves (adoption/bootstrap/reconcile/upgrade →
  Getting Started; benches/bench-registry → Architecture; session checklists +
  procedures → Agentic → Procedures; config/tooling-contract → Tooling). The
  `mddocs/management/index.md` categories table is the canonical home map.
- **Sections.** Each Management Plane section has one nav-root page (`index.md`
  or `README.md`) whose H1 is the section's identity; its "Contents" lists the
  sub-pages, and only the key ones are promoted to the sidebar.
- **ADRs.** Active ADRs are registered in
  `management/governance/decisions/index.md` (the auto-index hook inserts them) —
  the nav points to that index, not to individual ADR files in the sidebar.

## Adding a doc

1. Choose the section (see placement rules) and, if the section lacks a nav-root
   page, add/confirm one.
2. Add a node in `nav.yaml` (with `title` = curated label, `children` as needed).
3. `python3 mddocs/scripts/generate-summary.py` to regenerate `SUMMARY.md`.
4. `validate-docs.sh` (reconcile + links + nav sync + mdbook build).

## Curated labels vs file H1 (MDBOOK023)

`title` in `nav.yaml` is authoritative. The file's first H1 is the page heading.
mdBook's MDBOOK023 rule prefers them to match, and several labels here are
intentionally short/branded versus a verbose H1 (e.g. `FAQ Index` vs `FAQ`,
`MCP Tests` vs `MCP Server Test Scripts`). `generate-summary.py --warn-labels`
reports every mismatch so you can decide consciously:

- **Index/section pages:** keep the label matching the H1 where reasonable.
- **Curation only where it genuinely helps:** short labels are acceptable for
  grouped indexes (FAQ, Examples) and for ADRs whose H1 is a full sentence.

## Gotchas

- Don't hand-edit `SUMMARY.md`; it will be overwritten/flagged by `--check`.
- A `path` that does not resolve is a **hard `--check` failure** (fail-closed).
- The ADR auto-index hook (`update-summary-on-adr-write.py`, SH-0022) writes to
  `decisions/index.md`, not the sidebar — do not duplicate ADRs into `nav.yaml`.
- After a project migration
  ([`ac-project-context-migration`](../../../mddocs/management/reference/adoption/adopt-project-context.md)),
  regenerate the nav so migrated contexts appear under **Projects Plane**.

## Reference

- [`generate-summary.py` docs](../../../mddocs/scripts/generate-summary.md) (SH-0054)
- [`nav.yaml`](../../../mddocs/nav.yaml) — the manifest
- [`mddocs/management/index.md`](../../../mddocs/management/index.md) — the canonical
  category/home map (ADR-0029)
