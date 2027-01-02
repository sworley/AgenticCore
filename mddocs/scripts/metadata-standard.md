---
id: STD-0001
title: Script Metadata Standard
document_type: standard
status: active
lifecycle: active
domain: Management
category: Governance
process: script-metadata
owner: lead-engineer
related:
  paths:
    - ../management/governance/decisions/adr-0029-documentation-taxonomy-adoption.md
    - ../management/work/activities/ac-0013-taxonomy-reconciliation/index.md
---

# Script Metadata Standard

**Purpose.** Codify the annotation contract established by **ADR-0029 D4**
(annotate-first, restructure-later) so that every executable and its companion
documentation under `mddocs/scripts/` is classified consistently, and so that
future scripts, tests, and seed data added to the framework follow the same
contract. Operating rule: **annotate now, restructure later.** Physical
relocation is governed by a future migration ADR, not by this standard.

**Authority.** This is the operational standard; `ADR-0029` is the governing
decision and `AC-0013` is the reconciliation evidence.

---

## 1. Stable identifiers (IDs)

IDs are **stable and immutable once published** - independent of title or path
(principle P4). Do not reuse or renumber an ID; reassignment is a deliberate
reclassification (see §7).

| Kind | ID pattern | Example |
|---|---|---|
| Executable (`.sh`/`.py`/`.yaml`) | `SH-NNNN` | `SH-0001` |
| Script documentation sidecar | `<SH-NNNN>-doc` | `SH-0001-doc` |
| Index / overview doc | `SDX-NNN` | `SDX-001` |
| Reference doc | `REF-NNNN` | `REF-0001` |
| Seed template | `SEED-<NAME>` | `SEED-BACKLOG` |
| Standard doc | `STD-NNNN` | `STD-0001` |

Allocation: take the next free number in the sequence for the kind. The
registry in §8 is the navigation aid; each artifact's own `.meta.yaml` /
frontmatter is authoritative.

---

## 2. Executable metadata (`.meta.yaml` companion)

An executable that cannot carry YAML frontmatter natively (`.sh`, `.py`,
`.yaml`) gets a `.meta.yaml` companion in the **same directory**, using the
same field contract as frontmatter. The companion is clean single-document YAML
(no `---` delimiters).

| Field | Required | Value / enum |
|---|---|---|
| `id` | yes | `SH-NNNN` (stable) |
| `title` | yes | human-readable |
| `document_type` | yes | `script` |
| `status` | yes | `active` \| `template` \| `superseded` \| `retired` |
| `lifecycle` | yes | `active` \| `template` \| `shared` \| `activity-scoped` \| `superseded` \| `retired` |
| `domain` | yes | `Management` \| `Projects/<context>` |
| `category` | yes | `Adoption` \| `Agentic` \| `Architecture` \| `Assurance` \| `Audits` \| `Delivery` \| `Governance` \| `Operations` \| `Reference` \| `Security` \| `Testing` \| `Tooling` \| `Work` |
| `process` | yes | workflow slug it participates in |
| `owner` | yes | agent role from `.agents/_meta.yaml` |
| `allowed_in_adopter_repos` | yes | `true` \| `false` (default `false`) |
| `runtime_context` | yes (for `allowed_in_adopter_repos: true`) | `framework` \| `adopter` |
| `adopter_verify` | required when `runtime_context: adopter` | how the artifact is validated in an adopting project |
| `enforces` | no | `ADR-XXXX` - only for governance-enforcement scripts |
| `source_ticket` | no | `AC-XXXX` - only for project-activity scripts |
| `source_context` | no | `<context>` - only for project-activity scripts |
| `migrated_from` | no | path - only when `lifecycle: shared` |
| `related.paths` | no | relative paths to docs it is documented by or governs |

---

## 3. The four classes

Scripts are governed metadata, not directory placement. Each falls into one
class; the class drives the distinctive fields.

| Class | `domain` | `allowed_in_adopter_repos` | Distinctive fields |
|---|---|---|---|
| **1. Harness-owned tooling** | `Management` | `false` | - |
| **2. Harness-provided general-use** | `Management` | `true` | logically available to projects |
| **3. Project-activity script** | `Projects/<context>` | `false` | `source_ticket`, `source_context`, `lifecycle: activity-scoped` or `shared` |
| **4. Governance enforcement** | governed by mandating ADR | `false` | `enforces: ADR-XXXX` as primary identity |

A project-activity script that graduates to general use becomes `lifecycle: shared`
with `migrated_from` recorded; the physical move is a metadata-lifecycle change,
not a new file.

---

## 4. `allowed_in_adopter_repos` semantics

- `true`: harness-provided, supported for use in an adopted workspace (ships as
  part of the adoption surface).
- `false`: not part of the shipped, supported adoption surface - harness
  orchestration, internal state, or a one-shot bootstrap not meant to be re-run
  from inside an adopted workspace.

**Important:** this is a **governance/documentation contract** for what ships to
adopters, not an access control or permission. It never forbids use, but
`export-framework.sh` now honors it as the authoritative gate for the shipped
adoption surface (AC-0014 Stage 2, ADR-0015 D-9). The gate is **fail-closed**
(AC-0014 W1): an artifact ships **only** when it explicitly declares
`allowed_in_adopter_repos: true`; a missing, malformed, or any non-`true` value
(including `false`) is treated as not part of the supported surface and excluded.
For script-docs, the gate also honors the flag declared in `.md` frontmatter
(AC-0014 W2), so documentation for a non-shipping tool never reaches the adopter
tree. The supported adoption surface is the `allowed_in_adopter_repos: true` set.

### 4.1 `runtime_context` semantics and development scope (ADR-0043)

`runtime_context` records **where an artifact is functionally validated**, and
distinguishes the two harness-owned contexts. Both are **development scope**; the
harness governs no deployment environment.

| `runtime_context` | Meaning | Verification contract |
|---|---|---|
| `framework` | Runs / is validated in this harness repo (always a development context). | `allowed_in_adopter_repos: true`; the artifact must be functional and validated in-repo. |
| `adopter` | Runs / is validated in an **adopting project**'s development context (it needs an adopting project's `pyproject.toml` + generated lockfiles, which are not present in the packaging-free framework repo). | `allowed_in_adopter_repos: true`; a non-empty `adopter_verify` states how it is validated in the adopting project. It is **not** required to run in the framework repo. |

**Environment-scope invariant.** The framework is a **development-surface**
framework. It defines the framework and adopter **development** contexts only.
Promotion of framework-produced artifacts to a higher environment (test /
staging / production) is owned by the adopting (customer) repository and its
CI/CD; it is **outside the harness's authority** and is not encoded or gated
here.

**Guardrail posture (spirit of DoD & Zero Trust).** Security and guardrails are
applied *in the spirit* of DoD and Zero Trust - as a posture and principle, not
a literal compliance regime or environment gate. Consequently, and as a standing
rule: **a guardrail or constraint may never be the basis for removing a
legitimate adopter-facing artifact.** When a check cannot be satisfied, it
**escalates to the HIL** (flag / present options) rather than rejecting and
removing. This is the boundary-control rule that prevents the over-rigid
rejection of adoption tooling that the framework previously committed
(ADR-0032 Amendment 2026-11-20; re-scoped by ADR-0043).

---

## 5. Governed `document_type` vocabulary

The complete set of `document_type` values the harness governs, covering both
`.meta.yaml` executable companions and `.md` front-matter. `reconcile-metadata-registry.py`
(SH-0028) asserts every artefact's `document_type` is a member of this set.

| `document_type` | Used for |
|---|---|
| `script` | `.meta.yaml` companion for a single executable (holds the SH id, owner, class, `allowed_in_adopter_repos`) |
| `script-docs` | `.md` sidecar documenting a single executable (inherits domain/owner/category/process) |
| `index` | directory index / overview of a script group or management-plane home |
| `reference` | config / reference artifact not tied to one executable (including schemas, dependency locks, dependency declarations, and rendering assets) |
| `backlog` | backlog seed template (D6, `primary: false` + `redirect`) |
| `seed-template` | provisioned-workspace template |
| `standard` | governing standard / reference contract (this file) |
| `spec` | specification (for example the harness-wide `AGENTICCORE_SPEC.md` and its cross-plane pointer) |
| `analysis` | analysis / decision-support record (for example the AC-0013 activity index) |
| `runbook` | operational runbook or a compat stub retained at a legacy / transitional location |
| `procedure` | management-plane agentic procedure executed by the harness (deterministic, script/gate-backed harness machinery); home `management/agentic/procedures/` |

> The script-companion types (`script` in `.meta.yaml`, `script-docs` in `.md`,
> plus the primary `index` / `reference` set) are minted under `mddocs/scripts/`.
> The management-plane homes reuse `index` / `reference` / `spec` / `analysis` /
> `runbook` and add `procedure`. `procedure` carries no classification-ID kind
> (ADR-0029 introduces no new kind); it is distinguished by the
> `agentic/procedures/` home and its `category` identity.
>
> **Vocabulary conformance.** Unless a value is added to this table it is not
> governed. Adding a value is a change to ADR-0029's governed vocabulary and
> must be carried by a superseding ADR (forward-only, ADR-0035); do not add
> values casually.

---

### 5.1 Legacy / duplicate location handling (`primary` + `redirect`)

As the taxonomy is applied and content migrates to its canonical home, a
transitional path can end up duplicating a canonical artifact (for example a
legacy top-level tree vs. the taxonomy home it was folded into). Handle every
such duplication the same way, mirroring the ADR coexistence convention
(ADR-0029 / ADR-0035):

1. **Canonical home is `primary: true`.** The authoritative artifact lives at one
   `primary: true` location. It must **not** carry a `redirect` - that pairing is
   contradictory and is blocked by the `[REDIRECT-CONTRACT]` rule in
   `reconcile-metadata-registry.py` (SH-0028), which also prevents a redirect
   cycle.
2. **Legacy location keeps a compat stub.** Each duplicate doc at the legacy /
   transitional location is a `primary: false` compat stub carrying
   `redirect: <canonical path>` and a one-line `> moved / see <link>` pointer.
   Its `document_type` stays whatever describes it (`runbook`, `reference`,
   `index`, ...) - `runbook` is the documented home for a retained transitional
   stub.
3. **Lifecycle.** The stub keeps every existing inbound link resolving until it is
   re-pointed to the canonical home. Once no remaining link targets the legacy
   path, remove the stub and the legacy directory, and record the closure in the
   relevant ledger (e.g. `supersession-ledger.yaml` for ADRs, or a retired ref).

Never leave two `primary: true` copies of the same artifact in the tree - that is
exactly the duplication the taxonomy is meant to collapse. Use a stub + redirect,
never a silent duplicate; during a consolidated migration, re-point the links and
retire the legacy location in the same change.

---

## 6. Out of scope for this standard

- Physical relocation of scripts or docs (future migration ADR).
- Any change to `export-framework.sh` shipping behaviour.
- ADR-0015 (adoption model) semantics.
- `mddocs/scripts/seed/` provisioning templates' runtime behaviour.

---

## 7. Workflow: adding and reclassifying

### Add a new script
1. Create the script under the appropriate `mddocs/scripts/` subdirectory.
2. Allocate the next `SH-NNNN`.
3. Add a `.meta.yaml` companion (or frontmatter if natively supported) with all
   required fields (`id`, `title`, `document_type`, `status`, `domain`,
   `category`, `process`, `owner`) and resolvable `related.paths`.
4. Add an `SDX`/index entry if it belongs to a script group.
5. Reference it from the relevant runbook / `SUMMARY.md` if applicable.
6. Run `python3 mddocs/scripts/reconcile-metadata-registry.py --check` (SH-0028) to
   confirm the registry table (§8) matches the new metadata. This is blocking on
   any missing field, missing referenced executable, or unresolved `related.paths`
   (the completeness gate), so a new artifact cannot ship without a complete,
   current authoritative record.

### Reclassify a script (D3 - case-by-case)
1. Identify the change (class, `owner`, `category`, `allowed_in_adopter_repos`,
   `enforces`, `process`, etc.).
2. Edit the artifact's `.meta.yaml` / frontmatter on a branch.
3. Record the change and rationale (in the ticket/activity or a changelog).
4. Run `python3 mddocs/scripts/reconcile-metadata-registry.py --check` (SH-0028) to
   confirm the registry table (§8) reflects the reclassification.
5. Review and merge to `dev`. **No new ADR required** for a single
   reclassification - classification is adjustable data, not schema (see §9).
6. A change to the **schema/contract** itself (field set, enums, class set, or
   the meaning of a field) requires a **new ADR that supersedes** `ADR-0029`
   (forward-only supersede, ADR-0035) - not an in-place amendment.

---

## 8. Registry (current allocation)

| ID | Executable | Class | Owner | `allowed_in_adopter_repos` | `enforces` |
|---|---|---|---|---|---|
| SH-0001 | `bench-status.sh` | 2 | ops-engineer | true | - |
| SH-0002 | `provision-bench.sh` | 2 | ops-engineer | true | - |
| SH-0003 | `check-env.sh` | 2 | ops-engineer | true | - |
| SH-0004 | `check-links.sh` | 2 | docs-engineer | true | - |
| SH-0005 | `check-worktree-hygiene.sh` | 2 | ops-engineer | true | - |
| SH-0006 | `git-sync.sh` | 2 | ops-engineer | true | - |
| SH-0007 | `export-framework.sh` | 4 | release-engineer | false | ADR-0015 |
| SH-0008 | `read-audit-log.sh` | 2 | security-engineer | true | - |
| SH-0009 | `statusline-command.sh` | 2 | orchestrator | true | - |
| SH-0010 | `sync-agent-config.sh` | 2 | lead-engineer | true | - |
| SH-0011 | `setup/adopt.sh` | 1 | release-engineer | false | - |
| SH-0012 | `setup/model-distribution.sh` | 2 | lead-engineer | true | - |
| SH-0013 | `setup/phase2-dev-toolchain.sh` | 2 | infra-engineer | true | - |
| SH-0014 | `setup/python-env.sh` | 2 | ops-engineer | true | - |
| SH-0015 | `setup/tool-adapter.sh` | 2 | lead-engineer | true | - |
| SH-0016 | `setup/toolchain.sh` | 2 | infra-engineer | true | - |
| SH-0017 | `setup/verify-toolchain.sh` | 2 | infra-engineer | true | - |
| SH-0018 | `mcp-tests/run-all.sh` | 2 | ops-engineer | true | - |
| SH-0019 | `mcp-tests/test-mcp-filesystem.sh` | 2 | ops-engineer | true | - |
| SH-0020 | `mcp-tests/test-mcp-git.sh` | 2 | ops-engineer | true | - |
| SH-0021 | `mcp-tests/test-mcp-rag-docs.py` | 2 | ops-engineer | true | - |
| SH-0022 | `update-summary-on-adr-write.py` | 2 | docs-engineer | true | - |
| SH-0023 | `test-adopt-target-handling.sh` | 2 | release-engineer | true | - |
| SH-0024 | `test-export-framework-severance.sh` | 2 | security-engineer | true | - |
| SH-0025 | `test-provision-bench-substitution.sh` | 2 | ops-engineer | true | - |
| SH-0026 | `seed/bench-registry.yaml` | 1 | ops-engineer | false | - |
| SH-0027 | `seed/tasks.yaml` | 1 | lead-engineer | false | - |
| SH-0028 | `reconcile-metadata-registry.py` | 2 | docs-engineer | true | - |
| SH-0029 | `management/tooling/scripts/template-deploy.sh` | 2 | ops-engineer | true | - |
| SH-0030 | `management/tooling/scripts/team-adopt.sh` | 2 | ops-engineer | true | - |
| SH-0031 | `management/tooling/scripts/adoption_state.py` | 2 | ops-engineer | true | - |
| SH-0032 | `management/tooling/scripts/receipt_check.py` | 2 | ops-engineer | true | - |
| SH-0033 | `management/tooling/scripts/create_venv.py` | 2 | ops-engineer | true | - |
| SH-0034 | `management/tooling/scripts/install_dependencies.py` | 2 | security-engineer | true | - |
| SH-0035 | `management/tooling/scripts/validate_book.py` | 2 | docs-engineer | true | - |
| SH-0036 | `management/tooling/scripts/build.sh` | 2 | docs-engineer | true | - |
| SH-0037 | `management/tooling/git-hooks/pre-commit` | 2 | security-engineer | true | - |
| SH-0038 | `management/tooling/scripts/test_template_deploy.py` | 2 | ops-engineer | true | - |
| SH-0039 | `management/tooling/scripts/test_team_adopt.py` | 2 | ops-engineer | true | - |
| SH-0040 | `management/tooling/scripts/test_adoption_state.py` | 2 | ops-engineer | true | - |
| SH-0041 | `management/tooling/scripts/test_receipt_check.py` | 2 | ops-engineer | true | - |
| SH-0042 | `management/tooling/scripts/test_create_venv.py` | 2 | ops-engineer | true | - |
| SH-0043 | `management/tooling/scripts/test_install_dependencies.py` | 2 | security-engineer | true | - |
| SH-0044 | `management/tooling/git-hooks/test_pre_commit.py` | 2 | security-engineer | true | - |
| SH-0045 | `management/tooling/project_protection/test_profile_schema.py` | 2 | security-engineer | true | - |
| SH-0046 | `check-privacy.sh` | 1 | security-engineer | false | - |
| SH-0047 | `check-opencode-snapshots.sh` | 1 | security-engineer | false | - |
| SH-0048 | `validate-evidence-bundle.py` | 2 | security-engineer | true | - |
| SH-0049 | `check-agent-ops.sh` | 2 | lead-engineer | true | - |
| SH-0050 | `check-agent-ops-gate.sh` | 2 | lead-engineer | true | - |
| SH-0051 | `framework-gap.sh` | 2 | lead-engineer | true | - |
| SH-0052 | `calibrate-slis.py` | 2 | lead-engineer | true | - |
| SH-0053 | `upgrade-check.sh` | 2 | lead-engineer | true | - |
| SH-0054 | `generate-summary.py` | 2 | docs-engineer | true | - |
| SH-0055 | `migrate-projects.py` | 2 | docs-engineer | true | - |
| SH-0056 | `check-cve.sh` | 1 | security-engineer | false | - |
| SH-0057 | `management/tooling/scripts/check-cve-adopter.sh` | 2 | security-engineer | true | - |

> Note: the generated per-file `.meta.yaml` metadata is authoritative over this
> table. Reconcile the table here whenever a classification changes - or run
> `mddocs/scripts/reconcile-metadata-registry.py --check` (SH-0028) to verify this
> table matches the `.meta.yaml` metadata and report any drift. The
> `mddocs/management/tooling/` SH artifacts have executable paths reported
> relative to `mddocs/` (for example
> `management/tooling/scripts/validate_book.py`). The team-workspace provisioning
> and guardrail harness-coupled IDs (`SH-0029` through `SH-0034` and `SH-0037`
> through `SH-0044`) were **adopted as adopter-facing tooling** under ADR-0043
> (re-scope of the ADR-0032 Amendment 2026-11-20 rejection); they run and are
> validated in an adopting project (`runtime_context: adopter`).

### 8.1 Classification ID registry (index / reference / standard / seed)

| Classification ID | document_type | domain | Path |
|---|---|---|---|
| SDX-001 | index | Management | `scripts/mcp-tests/README.md` |
| SDX-002 | index | Management | `scripts/hooks-index.md` |
| SDX-003 | index | Management | `scripts/operations/index.md` |
| SDX-004 | index | Management | `scripts/setup/index.md` |
| SDX-005 | index | Management | `management/tooling/README.md` |
| STD-0001 | standard | Management | `scripts/metadata-standard.md` |
| STD-0002 | standard | Management | `management/audits/review-evidence-standard.md` |
| REF-0001 | reference | Management | `scripts/setup/init-opencode-settings.md` |
| REF-0002 | reference | Management | `management/tooling/mddoc-assets/collapsible-sidebar.css` |
| REF-0003 | reference | Management | `management/tooling/mddoc-assets/collapsible-sidebar.js` |
| REF-0004 | reference | Management | `management/tooling/mddoc-assets/external-links.js` |
| REF-0005 | reference | Management | `management/tooling/project_protection/profile.schema.json` |
| REF-0006 | reference | Management | `management/tooling/project_protection/requirements-test.txt` |
| REF-0007 | reference | Management | `management/tooling/python/requirements/runtime-linux-x86_64-cpython313.lock` |
| REF-0008 | reference | Management | `management/tooling/python/requirements/test-linux-x86_64-cpython313.lock` |
| REF-0009 | reference | Management | `management/tooling/python/requirements/verified-target.json` |
| SDX-006 | index | Management | `management/tooling/git-hooks/README.md` |
| SEED-CONTEXT | seed-template | Management | `scripts/seed/.core/agents/_context.md` |
| SEED-BACKLOG | backlog | Management | `scripts/seed/mddocs/backlog.md` |

> Note: as with section 8, the per-artifact frontmatter is authoritative over
> this table. `mddocs/scripts/reconcile-metadata-registry.py --check` (SH-0028)
> verifies both tables against the artifact metadata and reports any drift.
> The `mddocs/management/tooling/` reference artifacts (`REF-0002` through
> `REF-0009`; rendering assets, the project-protection schema, the dependency
> locks, and the dependency-target pin) each carry a `.meta.yaml` companion with
> `document_type: reference`. The harness-coupled reference artifacts (`REF-0006`
> through `REF-0009`) and the git-hook index (`SDX-006`) were **adopted as
> adopter-facing tooling** under ADR-0043 (re-scope of the ADR-0032 Amendment
> 2026-11-20 rejection); `runtime_context: adopter`.

---

## 9. References

- **ADR-0029** - `mddocs/management/governance/decisions/adr-0029-documentation-taxonomy-adoption.md` (governing decision; D4).
- **AC-0013** - `mddocs/management/work/activities/ac-0013-taxonomy-reconciliation/index.md` (reconciliation evidence).

---

## 10. Relationship to the review ledger and audit evidence

The harness has two distinct planes of structured data. This section records the
**current boundary** between them, so changes to either plane preserve the
relationship deliberately.

### The two planes

| Plane | Governs | Subject | Enforced by |
|---|---|---|---|
| **Metadata / frontmatter** (this standard) | *Static artifacts* - scripts, docs, runbooks, references, standards: what an artifact **is** (`document_type`, `domain`, `category`, `process`, `owner`, `allowed_in_adopter_repos`, `enforces`, `related.paths`) | The artifact contract | `reconcile-metadata-registry.py` (SH-0028) + §8 / §8.1 registry |
| **Review ledger** | *Dynamic process records* - reviewer runs and findings (security `SF`/`SR`, reviews `RF`/`RR`): what **happened** at a commit | Review evidence / audit trail | `mcp/review-ledger/server.py` (ADR-0050 D6, carrying forward ADR-0019 D-1..D-3), `fcntl` advisory locking, HIL-only finding status changes |

### How they touch today

- The ledger's **documentation and implementation are metadata-governed artifacts**:
  - `mddocs/management/assurance/reviews/ledger-runbook/review-ledger-runbook.md` -
    `document_type: runbook`, `category: Assurance`, `assurance_category: review-governance`,
    `governance_context: ADR-0050-D6` (carries forward ADR-0019-D7).
  - `mddocs/management/audits/*` - `category: Audits`, the home for gate-output evidence
    bundles (`audits/evidence/`).
- An artifact's `related.paths` may reference a ledger or audit doc, tying a governed artifact
  to the review / evidence that governs it.
- A finding's `file` / `line` points at an artifact file that itself carries metadata.
- The **link between the two planes** is defined by **STD-0002**
  (`mddocs/management/audits/review-evidence-standard.md`): the approval-record contract (an
  approval's optional `artifact_ids` - artifacts the review covered) and the **evidence bundle**
  that aggregates approvals + findings + gates, keyed to a **repo-local commit/ref**, validated
  by `validate-evidence-bundle.py` (SH-0048).

### Boundaries - what metadata does NOT govern

- **Ledger data is runtime data, not metadata.** `findings.yaml` is machine-local and gitignored
  (`.core/review-ledger/**/findings.yaml`); `reviewer-log.yaml` is tracked but carries no
  `document_type` / `category` / `owner` and is not validated by `reconcile`.
- **Ledger records are keyed to git commits, which are repo-local.** Metadata keys on artifact
  IDs; the ledger keys on commit / ref. The **link** between a ledger run / finding and the
  metadata contract it satisfies is expressed by **STD-0002** (approval-record `artifact_ids` +
  the evidence bundle), not by a field in `reconcile`.
- **The review-ledger MCP server is not itself a governed artifact** (it lives under `mcp/`,
  outside the SH annotation roots of `mddocs/scripts/` and `mddocs/management/tooling/`), though
  its runbook is.

### Adoption / severing consequence (ADR-0015 D-1, D-7.5)

Each adoption or re-export creates a **fresh, severed git repo** - a clean `git init`, no
framework remote, history, or shared objects. Commit-keyed ledger records therefore reference
**repo-local** commits only:

- The **framework** keeps its own commit-keyed review ledger.
- **Adopters** receive the ledgers as scaffolding (dirs + `.gitkeep` + the `opencode.json` MCP
  wiring) and populate them with **their own** commits; the data resets at each re-export.
- Any framework commit SHA that ships (e.g. a `framework-version.txt` value) is a **provenance
  marker**, not a resolvable git reference in the adopter repo.

> **Known gap (closed, see the adopt-surface fix):** the framework's populated `reviewer-log.yaml`
> previously **shipped** to adopters, carrying framework commit SHAs that do not exist in the
> adopter's severed repo. That data is now **excluded** from the adopt surface
> (`export-framework.sh`), so adopters get **empty scaffolding** (only `.gitkeep`/wiring) and
> populate it with their own commits. The framework's own provenance data (and its evidence
> bundles) remain framework-side. The **contract** for that populated evidence is defined in
> **STD-0002**, validated by `validate-evidence-bundle.py` (SH-0048).

---

## 11. `assurance` (certification) contract for project-context content

The project-context plane (`projects/<context>/`, ADR-0031) may carry an
`assurance` block in the context `index.md` frontmatter, recording that the
content was reviewed / verified / security-scanned and is provenance-tracked, so
it can be migrated or re-adopted as a **trusted bundle** (ADR-0044 D1-D3).

```yaml
assurance:
  verification: verified | reviewed | not-verified
  reviewed_by: docs-reviewer | security-reviewer | HIL
  review_ref: review-ledger/<id>       # the evidence backing the verdict
  security_scan: clean | scoped | not-scanned
  provenance_ticket: AC-XXXX           # the ticket that admitted the content
```

Field contract:

| Field | Required | Controlled vocabulary / notes |
|---|---|---|
| `verification` | yes | `verified` \| `reviewed` \| `not-verified`. `verified`/`reviewed` are trusted. |
| `reviewed_by` | yes (if trusted) | `docs-reviewer` \| `security-reviewer` \| `HIL`. Verdicts from these are a framework trust anchor (ADR-0044 D5); adopter self-certification is not. |
| `review_ref` | yes (if trusted) | The evidence record (a review-ledger id / audit ref) backing the verdict. Must point at an audit-able record. |
| `security_scan` | yes | `clean` \| `scoped` \| `not-scanned`. |
| `provenance_ticket` | optional | The `AC-XXXX` ticket that admitted the content. |

### 11.1 Content-integrity anchor

Content integrity is anchored by a context-level **per-path manifest** (e.g.
`assurance.manifest.yaml`) mapping each path to its sha256 (ADR-0044 D2). A
certification is only inheritable while the source content matches the manifest.
`migrate-projects.py` (SH-0055) hash-compares before trusting a certified
bundle; a mismatch forces re-verification (control inheritance does not carry
over a change).

### 11.2 Relationship

- `assurance` is a **field addition** to the project-context contract; it is not
  a new classification ID class (ADR-0043 D1).
- The assurance record never relaxes the absolute prohibited-content rule
  (ADR-0042 D6 / ADR-0016).
- The customer's canonical source repo stays out of scope (ADR-0042 D1); this
  contract governs the curated reference / artifact content about a context.

---

## 12. Project-plane migration provenance (ADR-0049)

Bulk project-plane imports in preserve/raw mode do not require per-document
framework metadata or ADR-0044 assurance. Instead, migration provenance lives
at the projects-plane top level:

- `mddocs/projects/migration-manifest.yaml` is the tracked, append-only ledger.
  It records migration id, mode, timestamp, source root/revision, source
  snapshot SHA-256, target revision, compact context records (id/name/status/
  file count/snapshot SHA-256/index repair/manifest path), unscoped/excluded
  paths, advisory counts, and blocking results. It is the durable "previously
  migrated" marker.
- `mddocs/projects/<context>/migration.manifest.yaml` is the compact per-context
  sidecar with `file_count`, `source_snapshot_sha256`, and `index_repair`; it
  does not persist a per-file hash map by default. Per-file
  `source_sha256`/`destination_sha256` entries are opt-in via
  `migrate-projects.py --record-file-hashes`. Copy-time SHA-256 verification is
  always performed transiently for every copied file.

Provenance records are not certification and do not replace ADR-0044 assurance.
Project-plane content (`mddocs/projects/**` except framework-owned
`projects/index.md`) is excluded from management-plane
metadata/category/redirect reconciliation, link/em-dash, and privacy gates;
`projects/index.md` and management docs remain gated. Only secrets/credentials/CUI
block a preserve import (ADR-0042 D6 / ADR-0016). See ADR-0049 for the reference
policy: only links resolving under `mddocs/` are inspected, and references
outside `mddocs/` are opaque.
