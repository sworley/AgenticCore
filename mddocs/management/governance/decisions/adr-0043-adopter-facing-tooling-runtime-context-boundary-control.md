---
category: Governance
---

# ADR-0043: Adopter-Facing Tooling and the Runtime-Context Boundary Control

**Date:** 2026-12-08
**Status:** accepted
**Supersedes:** ADR-0032
**Superseded by:** -

## Context

ADR-0032 (accepted 2026-11-17) established the classification-metadata and
standard-ID contract, then was amended twice: **2026-11-19** adopted the
team-workspace provisioning and adoption toolchain as canonical reusable tooling,
and **2026-11-20** formally rejected the harness-coupled subset of that
toolchain.

The **2026-11-20 rejection was over-rigid and it removed a critical open-source
adoption surface.** Its rationale was that the rejected tools (`template-deploy.sh`,
`team-adopt.sh`, `adoption_state.py`, `receipt_check.py`, `create_venv.py`,
`install_dependencies.py` + tests), the git commit guardrail (`git-hooks/`), the
dependency locks (`python/requirements/`), and the `requirements-test.txt`
pointer "cannot be made functional in this framework because they depend on
harness assets not present here" (a consuming project's `pyproject.toml` and its
generated lock files), and so were un-releasable under the Definition-of-Done
rule (PROCESS.md §4).

That reasoning mistakes the runtime context. These are **adopter-facing** tools
that run in an **adopting project**, which *does* have a `pyproject.toml` and its
generated lock files. The packaging-free framework repo is not their deployment
target; "cannot run in the framework repo" does **not** mean "not functional."
Applying the framework-internal Definition-of-Done to an adopter-facing surface
wrongly judges adopter tooling by an inapplicable gate, and strips the
adoption-security tooling (the pre-commit secret/credential guardrail and the
verified-lockfile dependency install) that a public repo most needs.

This ADR invests the framework with two lessons: (1) classify where an artifact
is validated so adopter-facing tooling is never misjudged, and (2) treat
security and guardrails *in the spirit of* DoD & Zero Trust - as a posture, not a
compliance regime or a removal gate. It supersedes ADR-0032 and embodies its
substance.

## Decision

### D1 - Classification metadata and standard-ID contract (embodies ADR-0032)

1. **Three distinct ID classes, not interchangeable.**
   - **(a) Governance IDs** - `ADR-NNNN` (decisions), `AC-NNNN` (tickets), and the
     ADR-0019 ledger IDs (`SF-`/`RF-`, `SR-`/`RR-`). Authoritative identities.
   - **(b) Classification IDs** - `SH-NNNN`, `SDX-NNN`, `REF-NNN`, `STD-NNN`,
     `SEED-<NAME>` for `mddocs/` artefacts. Metadata values that classify content.
   - **(c) Taxonomy-local IDs** - `CTX-<SLUG>` for adopted contexts (ADR-0031).
2. **Classification IDs are contracts.** Each is stable and immutable once
   published (never renumber or reuse), follows its documented kind pattern, and
   is registered in the metadata standard's registry.
3. **Minimize namespace sprawl.** Do not add a new ID kind without an ADR. The
   retired `ACT-`, `PROPOSAL-`, and `DKT-` tags stay retired.
4. **Governance identity is not delegated to metadata.** A classification ID does
   not grant authority; governance is carried by `ADR-`/`AC-`/ledger IDs.

### D2 - Re-adopt the adoption toolchain (reverses ADR-0032 Amendment 2026-11-20)

The team-workspace provisioning and adoption toolchain is **adopted as
adopter-facing tooling** under `mddocs/management/tooling/`, with
`allowed_in_adopter_repos: true`:

- `scripts/` - `template-deploy.sh`, `team-adopt.sh`, `adoption_state.py`,
  `receipt_check.py`, `create_venv.py`, `install_dependencies.py` and their tests
  (`SH-0029`..`SH-0034`, `SH-0038`..`SH-0043`).
- `git-hooks/` - the git commit guardrail `pre-commit` + tests + index
  (`SH-0037`, `SH-0044`, `SDX-006`).
- `python/requirements/` - the runtime/test lockfiles and the dependency-target
  pin `verified-target.json` (`REF-0007`..`REF-0009`).
- `project_protection/requirements-test.txt` (`REF-0006`).

Their classification-ID allocations are restored to the metadata standard
(§8 / §8.1).

### D3 - `runtime_context` contract (the boundary control)

Every tooling artifact under `mddocs/management/tooling/` must declare
`runtime_context`:

| Value | Meaning |
|---|---|
| `framework` | Validated in this harness repo (always a development context). Must be functional and validated in-repo. |
| `adopter` | Validated in an **adopting project**'s development context; it needs the consuming project's `pyproject.toml` + generated lockfiles not present in the framework repo. Must declare a non-empty `adopter_verify` contract. |

A `runtime_context: adopter` artifact is **not** required to run in the framework
repo. `reconcile-metadata-registry.py` (SH-0028) enforces this as a blocking gate
(`--check`).

### D4 - Environment-scope invariant

The framework is a **development-surface** framework. It defines the framework
and adopter **development** contexts only. Promotion of framework-produced
artifacts to a higher environment (test / staging / production) is owned by the
adopting (customer) repository and its CI/CD; it is **outside the harness's
authority** and is not encoded or gated here.

### D5 - Guardrail posture and the never-remove rule

Security and guardrails are applied **in the spirit of** DoD and Zero Trust - as
a posture and principle, not a literal compliance regime or environment gate.

**A guardrail or constraint may never be the basis for removing a legitimate
adopter-facing artifact.** When a check cannot be satisfied, it **escalates to
the HIL** (flag / present options) rather than rejecting and removing. This is
the boundary-control rule that prevents the over-rigid rejection of adoption
tooling committed by ADR-0032 Amendment 2026-11-20.

### D6 - Definition-of-Done scope clarification

The Definition-of-Done rule (PROCESS.md §4: "no silent technical debt", "must be
functional in this repository") applies to **framework-internal** capability
whose runtime context is the framework repo. Adopter-facing tooling is governed
by its own **adopter-verification contract** (`adopter_verify`), which states how
it is validated in the adopting project; it is not subject to the framework-internal
in-repo execution gate.

## Consequences

**Positive:**
- The adoption toolchain (including the secret/credential guardrail and
  verified-lockfile dependency install) is restored as a supported, documented
  adoption surface.
- The framework/adopter runtime distinction is a machine-checked boundary control,
  not a remembered guardrail; adopter-facing tooling can no longer be rejected for
  being unverifiable in the packaging-free repo.
- Guardrails are applied in the spirit of DoD & Zero Trust without ever being a
  removal basis.

**Negative / Trade-offs:**
- Adopter verification is a declared contract, not an in-repo proof; it relies on
  the adopting project's CI/tests running the shipped tooling.
- The `runtime_context` field adds ceremony to tooling metadata.

**Neutral:**
- ADR-0032's ID-contract substance is carried forward (D1), superseded not
  dropped. ADR-0015 (distribution/adoption), ADR-0006/0042 (plane / trust
  boundary), ADR-0016 (secrets), and ADR-0029 (taxonomy) remain authoritative for
  their own scope - but ADR-0029's "Immediate actions" note that references the
  ADR-0032 "retained subset" is **superseded by this ADR** (see Implementation
  Notes).

## Implementation Notes

- Restored the `mddocs/management/tooling/` toolchain files and added `.meta.yaml`
  companions with `runtime_context` + `adopter_verify`; restored the
  classification-ID allocations in metadata-standard §8 / §8.1.
- `reconcile-metadata-registry.py` gained the `runtime_context` boundary control
  (blocking on `--check`).
- ADR-0032 is recorded superseded in the supersession ledger
  (`supersession-ledger.yaml`), status transition `accepted -> superseded`;
  its file remains in the tree (`retired: false`).
- **Resolves a released-ADR cross-reference (ADR-0035 D4).** ADR-0029 (taxonomy
  backbone, released on `main`) lists as an immediate action: "Update the tooling
  home to the retained subset per ADR-0032 Amendment 2026-11-20." That instruction
  encodes the superseded ADR-0032 rejection and is superseded by this ADR: the
  tooling home is now governed by ADR-0043, and the "retained subset per ADR-0032"
  instruction no longer applies. ADR-0029's text is left as the released record
  (never edited in place, ADR-0035 D2); this ADR is the authoritative correction.

## Related

- [ADR-0032: Classification Metadata and Standard ID Contracts](adr-0032-classification-metadata-id-contracts.md) - superseded by this ADR
- [ADR-0035: ADR Evolution](adr-0035-adr-evolution-forward-only-supersede.md) - supersession convention
- [ADR-0015: Framework Distribution and Adoption Model](../../../adr/adr-0015-framework-distribution-adoption-model.md) - adoption surface (`allowed_in_adopter_repos`, D-9)
- [PROCESS.md §4 Definition of Done](../../../../PROCESS.md) - scope clarified in D6
