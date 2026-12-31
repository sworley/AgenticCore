---
id: STD-0002
title: Review Evidence and Approval Standard
document_type: standard
status: active
lifecycle: active
domain: Management
category: Audits
process: review-evidence
owner: lead-engineer
related:
  paths:
    - evidence/README.md
    - ../assurance/reviews/ledger-runbook/review-ledger-runbook.md
    - ../../adr/adr-0019-role-hierarchy-persona-convention-security-audit-contract.md
    - ../governance/decisions/adr-0029-documentation-taxonomy-adoption.md
    - ../../scripts/metadata-standard.md
    - ../../scripts/validate-evidence-bundle.py.meta.yaml
---

# Review Evidence and Approval Standard

**Purpose.** Define the contract that ties the **metadata plane** (what an artifact
*is*) to the **review-ledger plane** (what a reviewer *approved* at a commit),
keyed by **repo-local commit/ref**. This is the integration standard between
`metadata-standard.md` (STD-0001) and the review-ledger
([ADR-0050](../governance/decisions/adr-0050-harness-command-structure-workbench-authority.md)
D6, which carries forward the ADR-0019 reviewer-ledger and sign-off rules).

**Authority.** This is the operational standard; `ADR-0050` D6 supersedes ADR-0019 and
governs the reviewer ledger/sign-off rules (the ADR-0019 substance is carried forward),
`ADR-0029` governs the metadata plane, and `ADR-0015` D-1 / D-7.5 governs the repository
severing that makes commit/ref keying repo-local.

---

## 1. The two planes and the missing link

| Plane | Governs | Keys on | Enforced by |
|---|---|---|---|
| **Metadata / frontmatter** (STD-0001) | *Static artifacts* - what an artifact **is** | **artifact ID** (`SH-NNNN`, `STD-NNNN`, `REF-NNNN`, `ADR-NNNN`, `AC-NNNN`) | `reconcile-metadata-registry.py` (SH-0028) |
| **Review ledger** (ADR-0050 D6, carried from ADR-0019 D-5) | *Dynamic process records* - what **happened** at a commit | **commit / ref** (repo-local) | `mcp/review-ledger/server.py` + `fcntl` locking + HIL-only finding status |

The two planes never linked: metadata keys on IDs, the ledger keys on commits, and
there was **no contract that asserts *which governed artifact* a review covered**.
This standard supplies that link, and expresses it as a **repo-local** unit so it
survives adoption severing (ADR-0015 D-1 / D-7.5).

---

## 2. Keying rule - commit/ref is repo-local

A review-evidence unit is **keyed to a commit/ref**, and a commit/ref is
**repo-local**. Each adoption or re-export produces a fresh, severed git repo
(ADR-0015 D-1 / D-7.5); framework commit SHAs do **not** exist in an adopter repo.

Consequences (normative):

- An evidence artifact references a commit/ref that **must resolve in the repo
  that holds it**. A bundle written in the framework repo is about framework
  commits; a bundle written in an adopter repo is about the adopter's own
  commits.
- The **framework's provenance stays framework-side**; the framework's own
  authoring does not produce ledger-driven evidence bundles (see
  `mddocs/management/audits/evidence/README.md`). Adopters populate their own
  bundles with their own commits.
- A `framework-version.txt` value is a **provenance marker**, not a resolvable
  git reference in an adopter repo, and is never a valid `source_ref`.

---

## 3. Approval record contract

The **approval record** is the unit of *reviewer* evidence: one reviewer's
verdict on a commit/ref. It is the same record the review-ledger keeps as a
per-run entry (`reviewer-log.yaml`, ADR-0050 D6) - this standard formalizes its
contract and adds the **metadata link** field.

| Field | Required | Value / enum |
|---|---|---|
| `run_id` | yes | `SR-YYYY-MM-DD-NN` (security) or `RR-YYYY-MM-DD-NN` (reviews) |
| `source_ref` | yes | repo-local commit/ref/tag that **resolves in this repo** |
| `verdict` | yes | `clean` \| `approved_with_notes` \| `blocked` |
| `agent` | yes | reviewer persona (e.g. `security-reviewer`, `docs-reviewer`) |
| `timestamp` | yes | `YYYY-MM-DDTHH:MMZ` (UTC) |
| `finding_ids` | no | list of `SF-NNN` / `RF-NNN` produced in this run |
| `artifact_ids` | no | **artifacts this review covered** - governed IDs (`SH-NNNN`, `STD-NNNN`, `REF-NNNN`, `ADR-NNNN`, `AC-NNNN`) |

`artifact_ids` is the metadata link: it asserts that this approval covers the
governed artifact(s) identified in the metadata plane. It is **optional** (a run
may review nothing registry-governed), but when present each value must be a
governed ID (§5).

> **Ledger relationship.** The live `reviewer-log.yaml` record (ADR-0050 D6)
> remains unchanged and is the canonical per-run record the MCP server writes.
> This standard does not alter that schema; it documents the same record's
> contract and adds the `artifact_ids` link, which the evidence bundle carries
> (and which a reviewer may additionally record in the ledger).

---

## 4. Evidence bundle contract

The **evidence bundle** is the durable, validated aggregate captured at a
governance boundary. It assembles the approval records, the findings they
reference, the gate outputs, and the governed artifacts covered - keyed to a
single repo-local `source_ref`.

| Field | Required | Value / enum |
|---|---|---|
| `bundle_id` | yes | `EB-YYYY-MM-DD-NN` |
| `kind` | yes | `release` \| `supersession` \| `waiver` \| `activity_close` \| `review_gate` |
| `source_ref` | yes | repo-local commit/ref/tag that **resolves in this repo** |
| `created` | yes | `YYYY-MM-DDTHH:MMZ` (UTC) |
| `agent` | yes | agent that assembled it (e.g. `baseline-steward`) |
| `status` | yes | `pending` \| `complete` \| `superseded` |
| `approvals` | no | list of approval records (§3) |
| `findings` | no | list of findings the approvals reference (id, severity, status, file, description) |
| `gates` | no | list of `{name, result, detail?}` gate outputs captured at the boundary |
| `artifacts` | no | list of governed IDs the whole bundle covers |

**Self-consistency:** every `finding_ids` entry in an approval must appear in the
bundle's `findings` section, so the bundle stands alone as evidence.

**Captured at governance boundaries, not per-commit** - to avoid churn
(`mddocs/management/audits/evidence/README.md`): release, supersession, waiver,
activity close. A `review_gate` bundle may be captured per relevant change where
the project chooses to do so.

---

## 5. Governed artifact-ID vocabulary

`artifact_ids` and `artifacts` may contain only the governed ID kinds:

| Kind | Form | Existence checked |
|---|---|---|
| Harness executable | `SH-NNNN` | must be in metadata-standard §8 |
| Standard / reference / index / seed | `STD-NNNN` / `REF-NNNN` / `SDX-NNN` / `SEED-*` | must be in metadata-standard §8.1 |
| Decision record | `ADR-NNNN` | must be an ADR file in the repo |
| Activity / ticket | `AC-NNNN` | format-only (tickets are seeded / adopter-local) |

---

## 6. Validator (SH-0048)

`mddocs/scripts/validate-evidence-bundle.py` is the fail-closed validator for the
§3 / §4 contracts. It:

- enforces required fields and enum values;
- validates `bundle_id`, `run_id`, `finding_id`, and timestamp formats;
- resolves `source_ref` against **this repo's** git store (never assumes a
  framework commit is portable);
- checks `artifact_ids` / `artifacts` against the governed registry (§5);
- enforces bundle self-consistency (§4).

Run from the repository root:

```sh
python3 mddocs/scripts/validate-evidence-bundle.py          # scan the evidence dir
python3 mddocs/scripts/validate-evidence-bundle.py --file path/to/bundle.yaml
```

It exits non-zero on any defect (fail-closed) and zero when no bundles are
present. It is `allowed_in_adopter_repos: true`, so it ships to adopters and
validates bundles against *their* repo-local commits.

---

## 7. Adoption consequence

- **Framework side:** the contract and validator are framework artifacts; the
  framework's own provenance (release notes, gate outputs) may adopt this
  contract, but the framework is not required to produce bundles (its authoring
  does not use the review ledger).
- **Adopter side:** adopters receive the standard, the validator, and the
  `audits/evidence/` scaffolding, and populate it with their **own** commits. The
  framework commits **no** bundles today (its authoring does not use the
  review ledger), so nothing ships. Because `audits/evidence/` is part of the
  shipped surface, a framework-produced bundle would need to be **excluded**
  from the adopt surface (same fail-closed pattern as the review-ledger data
  exclusion) before the framework begins committing bundles - recorded here as a
  **follow-up guard**, not implemented in this standard's adoption.
- **Re-export:** bundles are repo-local provenance; they reset at each re-export,
  consistent with the empty-ledger scaffolding behavior.

---

## 8. References

- **ADR-0050** - `mddocs/management/governance/decisions/adr-0050-harness-command-structure-workbench-authority.md`
  (D6 reviewer gates/ledger/sign-off package; supersedes ADR-0019, which remains the
  historical record for D-1..D-7).
- **ADR-0029** - `mddocs/management/governance/decisions/adr-0029-documentation-taxonomy-adoption.md`
  (metadata plane; `category: Audits`).
- **ADR-0015** - `mddocs/adr/adr-0015-framework-distribution-adoption-model.md`
  (D-1 / D-7.5 severing - why commit/ref is repo-local).
- **STD-0001** - `mddocs/scripts/metadata-standard.md` (metadata plane; §10 boundary).
- `mddocs/management/assurance/reviews/ledger-runbook/review-ledger-runbook.md`
  (the review-ledger MCP server).
- `mddocs/management/audits/evidence/README.md` (evidence-bundle home).
- **SH-0048** - `mddocs/scripts/validate-evidence-bundle.py` (validator).
