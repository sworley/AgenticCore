---
id: SH-0054-doc
document_type: script-docs
status: active
lifecycle: active
title: mdBook navigation (SUMMARY.md) generator / validator (script docs)
domain: Management
category: Operations
process: docs-navigation
owner: docs-engineer
allowed_in_adopter_repos: true
related:
  paths:
    - generate-summary.py
    - ../nav.yaml
    - ../SUMMARY.md
---

# generate-summary.py - mdBook Navigation Generator / Validator

`generate-summary.py` renders the mdBook navigation pane
([`SUMMARY.md`](../SUMMARY.md)) from the declarative manifest
[`nav.yaml`](../nav.yaml), and can verify they are in sync. It makes the sidebar
a *validated, machine-readable artifact* instead of a hand-edited markdown file.

**How the nav is derived.** The mdBook sidebar is produced entirely from
`SUMMARY.md` (there is no separate "navigation TOML" - `book.toml` is config
only). This script is the single place that writes `SUMMARY.md`, so the
taxonomy lives in `nav.yaml` and the rendered `SUMMARY.md` cannot drift
from it.

## Usage

| Command | Effect |
|---|---|
| `python3 generate-summary.py` | Regenerate `mddocs/SUMMARY.md` from `mddocs/nav.yaml` |
| `python3 generate-summary.py --check` | Fail non-zero if `SUMMARY.md` is out of sync or a nav path is missing |
| `python3 generate-summary.py --warn-labels` | Also report curated-label vs file-H1 mismatches (advisory, MDBOOK023) |
| `python3 generate-summary.py --init` | Bootstrap `nav.yaml` from an existing `SUMMARY.md` (one-time) |

## What it enforces

- **Fail-closed paths.** Every `path` in `nav.yaml` must resolve to a real file
  under `mddocs/`; a stale or typo'd entry is a hard error under `--check` (same
  philosophy as `check-links.sh`).
- **Determinism.** The generated `SUMMARY.md` uses a fixed format; `--check`
  compares structure (ignoring blank/separator lines) against the on-disk file.
- **Label integrity (advisory).** Curated labels are authoritative in `nav.yaml`.
  Where a label differs from the file's first H1, `--warn-labels` (and `--check`)
  report it as a warning - mdBook MDBOOK023 prefers them to match, but many nav
  labels here are intentionally short/branded versus verbose file H1s.

## `nav.yaml` schema (v1)

```yaml
schema: nav/v1
nav:
  - { prefix: true, path: index.md, title: Introduction }   # unnumbered top chapter
  - { heading: Documentation Planes }                        # part title (unclickable)
  - { path: management/index.md, title: Management Plane, children: [...] }
```

`prefix: true` renders an unnumbered top-level link; `{ heading: ... }` renders
a part-title separator; other nodes are numbered chapters and may nest
`children`.

## Owner / scope

Maintained by the harness (docs-engineer). `allowed_in_adopter_repos: true` -
adopters regenerate the nav from their own `nav.yaml` (e.g. after a project
migration). See the [`ac-nav` skill](../../.agents/skills/ac-nav/SKILL.md) for the
placement rules this script encodes.
