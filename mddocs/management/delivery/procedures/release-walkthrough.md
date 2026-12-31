---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Delivery
purpose: Worked example of cutting a release through all HIL gates
---

# Example: Release Process

**Scenario:** The team is ready to cut `v0.6.0` - the next AgenticCore release,
from the `v0.5.0` baseline. Shows the full release workflow from version proposal
through release branch and README update, with all HIL gates.

---

## 1. Task Created

The HIL signals readiness: *"dev looks good, let's do v0.6.0."*

**`.01` Lead-Engineer (`baseline-steward` persona)** - the framework release owner/gate -
creates the release ticket in `tasks.yaml` and owns the release end-to-end:

```yaml
- id: TC-010
  title: "Release v0.6.0"
  description: "Cut the next AgenticCore release from the v0.5.0 baseline."
  acceptance_criteria:
    - "mddocs/management/delivery/releases/v0.6.0.md committed to main"
    - "Security-reviewer APPROVED on release branch"
    - "Tag v0.6.0 pushed"
    - "Branch release/v0.6.0 cut and pushed"
    - "README as-built updated"
  priority: P1
  size: M
  agent: baseline-steward
  status: ready
```

`.01` Lead-Engineer provisions bench `.02` on branch `release/TC-010-v0.6.0-prep` and
tasks **release-engineer** to execute the tactical mechanics. `dev` and `main` are
PR-only (ADR-0036); release integration goes through HIL-owned PRs.

---

## 2. Version Confirmed (G-1)

Release-engineer collects evidence:

```sh
git log $(git describe --tags --abbrev=0 2>/dev/null || git rev-list --max-parents=0 HEAD)..HEAD --oneline
```

Output shows the adoption-toolchain and release-process formalization work merged
to `dev` since the v0.5.0 baseline - capabilities, backward compatible.

Release-engineer proposes to baseline-steward → surfaced to HIL:

> "Proposed: v0.6.0. Minor release from the v0.5.0 baseline. Semantic versioning:
> MAJOR.MINOR.PATCH - this is a MINOR bump (new capabilities, backward compatible)."

HIL: *"Confirmed. v0.6.0."*

---

## 3. Release Prep Branch Created (G-2)

```sh
git checkout main
git pull origin main
git checkout -b release/v0.6.0-prep
```

---

## 4. Release Notes Written (G-3)

Release-engineer creates `mddocs/management/delivery/releases/v0.6.0.md` from the template,
consolidating:
- All tickets in `tasks.yaml` at `status: merged`
- Active ADRs accepted in this cycle (`mddocs/management/governance/decisions/`, plus
  historical records as needed)
- Commit history

Requests security-reviewer pass:
> "@security-reviewer please review release/v0.6.0-prep - release notes and
> all framework artifacts."

Security-reviewer responds:

```
SECURITY REVIEW VERDICT: APPROVED

Summary: No credential patterns, no sensitive values, no supply chain concerns
         in release artifacts.

Findings: none

Required actions before merge: none
```

---

## 5. Release Notes Reviewed by HIL (G-4)

baseline-steward surfaces: *"Release notes for v0.6.0 are at
`mddocs/management/delivery/releases/v0.6.0.md` on branch `release/v0.6.0-prep`.
Security-reviewer: APPROVED. Ready for your review."*

HIL reviews, requests one change: *"Add a note in Known Limitations that
the CI pipeline (TC-002) is still pending."*

Release-engineer updates the notes. baseline-steward re-surfaces.

HIL: *"lgtm on the notes."*

---

## 6. Merge Prep Branch to Main (G-5)

Release-engineer executes. baseline-steward confirms with HIL:

> "Ready to merge `release/v0.6.0-prep` to `main`. Confirm?"

HIL: *"Go ahead."*

```sh
git push origin release/v0.6.0-prep
# HIL opens and merges the PR release/v0.6.0-prep -> main (main is PR-only; never
# push directly to main). If merged locally, use --no-ff under HIL direction.
git checkout main
git pull --ff-only origin main    # if a remote is configured
```

---

## 7. Tag Created and Pushed (G-6)

baseline-steward confirms with HIL:

> "Ready to tag `v0.6.0` from `main` at SHA `abc1234`. Confirm?"

HIL: *"Confirmed."*

```sh
git tag -a v0.6.0 -m "release: v0.6.0"
git push origin v0.6.0
```

---

## 8. Release Branch Cut (G-7)

> "Ready to cut `release/v0.6.0` from tag `v0.6.0`. Confirm?"

HIL: *"Go ahead."*

```sh
git checkout -b release/v0.6.0 v0.6.0
git push origin release/v0.6.0
git checkout main
```

---

## 9. README As-Built Updated (G-8)

Release-engineer updates `README.md`:

```markdown
## As-Built

| Version | Date | Release Notes | Status |
|---|---|---|---|
| v0.6.0 | 2026-06-22 | [Release Notes](../releases/v0.6.0.md) | current |
```

Commits on a branch and lands through the HIL-owned PR flow (never push directly to
`main`); `.01` confirms with the HIL and prepares the PR for the HIL to create/merge.

---

## 10. Completion Recording

As `.01` Lead-Engineer (`baseline-steward` persona), update `tasks.yaml` in the final PR:
mark the release ticket and scoped tickets `released` with `released_in: v0.6.0`
(ADR-0026/ADR-0046). Tear down bench `.02` with HIL authorization; the bench branch
remains durable unless the HIL explicitly retires it (ADR-0051).

---

## Key Points

- Eight explicit HIL gates - no gate covers any subsequent gate
- Ownership split: **`.01` Lead-Engineer (`baseline-steward` persona)** owns/gates the framework release; **release-engineer** executes the tactical mechanics under its tasking (`HIL -> .01 Lead-Engineer (baseline-steward persona) -> release-engineer`)
- Security-reviewer pass is mandatory before HIL sees the release artifacts
- One correction requested by HIL during notes review - incorporated before LGTM
- Release-engineer never pushes autonomously - every push is confirmed
- Completion is recorded in `tasks.yaml` in the final PR - `.01` Lead-Engineer owns the bookkeeping; no self-relay through `relay-pending.md`
