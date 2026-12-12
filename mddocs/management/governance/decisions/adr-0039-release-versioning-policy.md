---
category: Governance
---

# ADR-0039: Release Versioning Policy (Semantic Version Triggers)

**Date:** 2026-11-30
**Status:** accepted

## Context

AgenticCore releases are versioned `vX.Y.Z` and distributed as severed baseline
exports (ADR-0015). The release process (`release-process.md` Step 1) requires a
`"MAJOR/MINOR/PATCH justification"` but never defines the criteria, so the choice
is a per-release judgment by baseline-steward + HIL. This ambiguity surfaced
during the provider-agnostic model-profile + Agent-Ops decouple (ADR-0038 +
ADR-0037): it was unclear without an objective rule whether that change was a
minor or major release.

Separately, there is no explicit rule for where a new ADR number is allocated
from. Because ADRs are authored during development and land on `dev` before
release, numbering from `main` (the released snapshot) is both backwards and
collision-prone: `main` lags `dev`, so a number allocated from `main` can collide
with an ADR already on `dev`.

## Decision

Adopt a documented semantic-version policy with explicit triggers, and codify the
ADR-numbering rule.

### Version triggers

- **Major** (`X+1.0.0`): one or more of -
  - Deprecating or removing a documented public interface, compatible shim, or
    supported adoption path (e.g. dropping the legacy `.agents/model-profile.yaml`
    shim).
  - A breaking change with **no** migration path for adopters on a prior released
    baseline.
  - A deliberate architecture/interface boundary that forces a
    **full-reconciliation** upgrade (HIL sign-off).
- **Minor** (`X.Y+1.0`): a backward-compatible new capability, **or** a single
  `Required`-class adopter migration **with** documented migration notes (existing
  precedent: v0.6.0, v0.9.0).
- **Patch** (`X.Y.Z+1`): a bug or security fix with no interface change; adopters
  need not track every patch.

### ADR-numbering rule

Allocate new ADR numbers against **`dev`** (the integration level), never `main`.
ADRs are authored and merged to `dev` before release; `main` is the released
snapshot and lags `dev`. Numbering from `main` would collide with an ADR already
on `dev` (e.g. the provider-agnostic/Agent-Ops work would have collided with
ADR-0037). Only refine/merge into `main` at release.

### Legacy ADR immutability

The historical ADRs in `mddocs/adr/` (ADR-0000 through ADR-0028) are released,
canonical records and are **never changed by amendment or addendum** (ADR-0035
D1/D2). A change to a legacy decision must be authored as a **new** ADR in the
active location `mddocs/management/governance/decisions/`, must `supersede` the
legacy record, and must be recorded in the supersession ledger (`ADR-0035` D3).
The legacy file itself is never modified except for the allowed metadata
transition to `superseded` with `Superseded by: <new ID>` (the only permitted
change to a released ADR, per ADR-0035 D2). There is no in-place addendum to a
legacy ADR, and no physical rewrite of the historical file.

### This release classification

The provider-agnostic model-profile + Agent-Ops decouple (ADR-0038 + ADR-0037) is
shipped as a **MAJOR** release, per the deliberate-architecture-boundary trigger
(architecture boundary + full-reconciliation decision; HIL sign-off, 2026-11-30).
Given the `v0.9.0` baseline, the next major is **`v1.0.0`** (the exact number is
confirmed by baseline-steward at Step 1 / G-1).

## Consequences

**Positive:**
- Uniform, defensible version bumps; the classification is objective, not ad hoc.
- ADR numbering is collision-safe (numbers track `dev`, not `main`).
- A major release now carries an explicit, deliberate signal to adopters that a
  full reconciliation is required.

**Negative / Trade-offs:**
- Introducing the policy at the same time as the first major boundary means the
  release is large; the policy would benefit future releases most.
- The `0.x` -> `1.0.0` transition is a notable, deliberate reset for adopters.

**Neutral:**
- The adopter reconciliation model (`adopter-reconciliation.md`) already treats a
  major release as a full-reconciliation, HIL-signed upgrade.

## Implementation Notes

- `release-process.md` **Step 1**: the "ADRs accepted since last release"
  evidence should enumerate `mddocs/management/governance/decisions/` (where
  ADR-0035+ live), not only `mddocs/adr/` (which tops out at `adr-0028`); and ADR
  numbers are checked against `dev`.
- `adopter-reconciliation.md`: a major release triggers full reconciliation review.
- Release notes: `mddocs/management/delivery/releases/UNRELEASED.md` captures the
  candidate entry for this major release.
