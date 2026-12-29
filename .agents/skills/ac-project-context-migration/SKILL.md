---
name: ac-project-context-migration
description: Migrate a prior harness's project contexts (projects/<context>/) into a freshly adopted harness. Decide which content is harness-owned documentation about a context vs customer work product (boundary/HIL), allocate the CTX slug, seed the context index, wire the projects plane nav, and run the migrate-projects.py script. Use when carrying projects/ content into a new harness, after adopt.sh, or re-adopting existing contexts.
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

## Step 4 - Run the migration script (agent-operated mechanics)

Run from the **target harness repo root**:

```
python3 mddocs/scripts/migrate-projects.py --source <prior-root-or-projects-dir> \
    [--exclude <glob>] [--report <path>] [--yes]
```

`--source` accepts a prior harness root containing `mddocs/projects/`
(current layout) or `projects/` (legacy), or a direct `projects/` directory. The
destination is this harness (`mddocs/projects/`); there is no `--destination`
flag. The source is read-only; the script refuses a source/destination overlap.

If the harness is being created now via `export-framework.sh`, the one-shot
initial-adoption form is `--target <base> --migrate-projects <dir>` (the `.01`
suffix is appended to the BASE target; do not pass an already-suffixed path).
`adopt.sh` has no migrate flag - after it creates the harness, run this skill
in-place in the created `.01` harness.

Dry-run first (writes the coverage/preflight report with `--report`), then
`--yes`. The adopt flow:

- **Preflights full coverage:** lists contexts, every file with tracked /
  local-only counts, excluded/ignored paths, nested Git repositories and
  symlinks (explicitly excluded, not copied per ADR-0006/ADR-0042), and
  uncovered top-level files or directories without `index.md` (blocking until
  HIL adds an index or `--exclude` is given).
- **Repairs minimally:** only writes a context `index.md` when a semantic
  ADR-0031 field is missing; compliant files copy byte-for-byte; stable
  `CTX-*` IDs are preserved; malformed YAML fails closed; assurance manifest
  hash mismatches surface as blocking findings (ADR-0044 D3).
- **Preflights destination gates before writing:** metadata vocabulary
  (`document_type` / `category`), redirect contract, em-dash, links and
  anchors (code fences stripped), privacy/secret patterns, nav targets, and
  assurance manifests. Blocking findings leave the target unchanged; surface
  them to the HIL or exclude an intentional legacy path.
- **Merges, does not replace:** existing destination contexts and nav are
  preserved; registry rows and nav labels come from frontmatter `id`, `title`,
  `purpose`, `status`; the old project nav/`SUMMARY.md` subtree (including
  sub-pages) is merged into the Projects Plane node; `SUMMARY.md` is
  regenerated via `generate-summary.py`.

Exit `0` means clean; exit `1` means error, blocking preflight findings, or
unresolved recovery holds.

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

## Additive recovery (already-populated adopter release)

Fresh adoption only carries whole contexts. A **second** migration into an
already-populated adopter release cannot add **missing files** inside an existing
context - the `adopt` flow leaves an existing directory intact. Use the `recover`
mode for that. It copies missing files per file, pins source/target revisions,
and records a per-path **disposition contract** so genuine policy boundaries
escalate to the HIL rather than being guessed and refused at a category level.

```
python3 mddocs/scripts/migrate-projects.py --source <prior-root> --mode recover \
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

## Assurance / certification (verify-before-trust)

Per ADR-0044, a certified, content-unchanged context is a **trusted bundle** that
moves as-is, while anything uncertified or changed is surfaced to the HIL:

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

- **Never** copy customer source/secrets/bulky/sensitive outputs. The adopt
  preflight excludes nested Git repositories and symlinks and scans planned
  content for privacy/secret patterns; fix or HIL-decide before applying.
- Old project sub-documents are copied verbatim. If they use a legacy
  `document_type` / `category`, an em-dash, or a broken link/anchor, the
  preflight blocks; map/fix them to the new harness gates (or `--exclude` an
  intentional path) rather than bypassing validation.
- Uncovered paths (top-level files, directories without `index.md`) are a HIL
  decision: add a context index or pass `--exclude <glob>` explicitly.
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
