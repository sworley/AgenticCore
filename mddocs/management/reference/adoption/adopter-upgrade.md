---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Reference
purpose: Upgrade an adopted project to a newer harness version
---

# Adopter Upgrade Runbook

**Defined by:** ADR-0015 (distribution and propagation)
**Audience:** AgenticCore adopter project stewards
**Companion:** [Adopter Reconciliation Model](adopter-reconciliation.md)

> **What's new (this change):** Upgrading no longer starts with a blind
> re-export + manual reconcile. It now starts with **`upgrade-check.sh`** -
> a decision gate that tells you whether the forward delta from your recorded
> baseline to the target is a **clean, low-risk patch** you can adopt, or whether
> you must **re-export a fresh harness and carry the project plane over**. The
> gate is **ancestry-based, not version-based**: a candidate upgrade must share
> ancestry with your current baseline (`merge-base(baseline,target) == baseline`),
> else it is a **hard stop (`RE-EXPORT`)**. It also enforces the **ADR
> namespace/plane rule** so your project ADRs (`<PROJECT> ADR-NNNN`) never collide
> with the framework's `AC ADR-NNNN`. This runbook replaces the previous
> "manually reconcile the delta" description with a gated, repeatable path.

---

## Overview

An adopter's repo is a **severed, versioned export** (ADR-0015 D-1) - it starts from
a clean `git init` with no framework remote, upstream reference, or commit history.
The relationship between framework and adopter is **baseline-versioned, not
continuously coupled**: there is **no automatic pull** and **no in-place framework
upgrade of an already-adopted tree**.

Upgrading means moving from your recorded baseline to a newer framework ref. This
runbook uses **`upgrade-check.sh`** as the decision gate: it tells you whether the
forward delta is a **clean, low-risk patch** you can adopt, or whether you must
**re-export a fresh harness and carry the project plane over**. The gate is
**ancestry + conflict-free + posture-preserving** - version *numbers* are only
identifiers, not the safety test.

> **Do not run `export-framework.sh` inside a previously-adopted tree.** Framework
> baselines are severed and cannot be retrofitted in place (ADR-0015). Re-export into
> a new working copy and reconcile.

---

## The upgrade decision gate

Run `upgrade-check.sh` from a framework checkout against your adopted tree:

```sh
mddocs/scripts/upgrade-check.sh --src <framework-checkout> --dst <current-adopter> [--against <ref>]
```

`--against` defaults to `dev` (the latest integration harness); pass a release tag
(e.g. `--against v1.0.0`) or any branch for a released/branch upgrade. It emits a
verdict:

| Verdict | Meaning |
|---|---|
| **UPGRADE** | Ancestry shared, zero conflicts, posture preserved - safe to adopt the delta |
| **UPGRADE_VALIDATE** | Ancestry shared, zero conflicts, but the delta touches guardrail/boundary paths - run a security-review first |
| **RECONCILE** | Ancestry shared but the adopter customized file(s) that changed upstream, and/or has ADR/namespace issues - reconcile (or re-export) |
| **RE-EXPORT** | Ancestry **not** shared (diverged/unrelated) - **HARD STOP**; re-export + carry the project plane over |
| **RE-ADOPT** | Baseline cannot be determined (missing/unresolvable `source_commit`) - re-adopt to capture it first |

**The line (doable vs. new export):**

- **Doable (adopt the delta)** = **RE-EXPORT is not reached** (ancestry shared) **AND**
  **no conflicts** (files the adopter customized did not also change upstream) **AND**
  **posture preserved** (guardrail/boundary deltas validated). Otherwise you're at
  **RECONCILE** or **RE-EXPORT**.
- **Call it (new export + export/import project items)** = **RE-EXPORT** (ancestry
  not shared), or **RECONCILE** that is structural/heavy. The hard-stop path is the
  current distribution process: a fresh export of the latest harness, then carry the
  **project plane** (`mddocs/projects/`) over.

### Why ancestry, not version

The safety property you need is a **clean forward patch**: `baseline..target` is only
a forward delta when `baseline` is an ancestor of `target`. `upgrade-check.sh`
enforces this strictly via `git merge-base`: if `merge-base(baseline,target) !=
baseline` (diverged) or there is no common ancestor (unrelated), the ancestry is not
shared and the tool stops with **RE-EXPORT**. Two commits that look "close in version"
but share no ancestry cannot be cleanly patched.

---

## ADR namespace & plane discipline (upgrade prerequisite)

Framework and adopter decisions live in **separate planes** with **independent number
spaces**. Mixing them is the most common cause of an upgrade conflict.

| Plane | Location | ADR identifier | Owned by |
|---|---|---|---|
| **Management** | `mddocs/management/governance/decisions/` | `AC ADR-NNNN` | Framework (`.01` lead-engineer) |
| **Project** | `mddocs/projects/<context>/decisions/` | `<PROJECT> ADR-NNNN` | Adopter (`.00` HIL/HIL-assistant) |

Rules to avoid collisions:

- **Never** create a bare `ADR-NNNN-*.md` file in the framework management-plane
  decisions directory. That space is reserved for `AC ADR-NNNN`. Draft project ADRs
  as `<PROJECT> ADR-NNNN` under `mddocs/projects/<context>/decisions/`.
- **Never** hand-edit the framework's governance indices (`decisions/index.md`,
  `mddocs/SUMMARY.md`, `supersession-ledger.yaml`) to add project rows. If you need a
  project ADR listed, put it in your project plane and reference it; re-append project
  rows only after adopting a new framework index during an upgrade.

`upgrade-check.sh` flags violations: a bare ADR file in the management plane, or a
modified framework governance index, shows up as a **namespace issue** and forces
**RECONCILE**. Resolve it (move the SQL/ADR to the project plane, re-append project
rows after adopting) before upgrading.

---

## The `.00` HIL workspace (upgrade preservation)

`.00` is the HIL/customer workspace - a long-living git worktree of `.01` on branch
`workspace/owner`, normally a sibling at `<base>.00`. It is not part of the framework
delta and `upgrade-check.sh` evaluates the `.01` tree only (reporting whether the
sibling `.00` is present), but upgrades must preserve it:

- **In-place upgrade (UPGRADE / UPGRADE_VALIDATE):** never delete, move, recreate, or
  reprovision `.00`; keep its customer repositories untouched. If canonical Pattern H
  overlay inputs changed, refresh `.00/AGENT.md`, `.00/AGENTS.md`, and
  `.00/opencode.json` in place using the documented refresh procedure. Keep its `locked: true` bench-registry entry.
- **Hard-stop RE-EXPORT / RE-ADOPT:** keep the existing `.01` + `.00` pair intact for
  rollback. Do not delete, move, reattach, or point the old `.00` worktree at a new
  repository. A fresh `.01` gets its own `.00` only via fresh adoption
  (`adopt.sh` Step 9) or explicit HIL-directed `provision-bench.sh --pattern h` after
  the new repository/initial commit exists. Customer repositories/content in the old
  `.00` are not part of the framework export - HIL decides and explicitly directs any
  copy or retirement; never copy customer repos into the new `.00` automatically.
- If the fresh export is produced with `export-framework.sh` directly rather than
  `adopt.sh`, `.00` is not provisioned automatically; provision it from the new `.01`
  (HIL direction) before treating the new deployment as complete.

## Prerequisites

- The adopter's current baseline version: read the repo-root `framework-version.txt`
  (`release:` + `source_commit:`), written by `export-framework.sh` at initialization.
- The target framework ref you are upgrading to (a release tag, or a branch such as
  `dev`).
- A recent backup of the adopter's customizations (or the adopter repo itself).
- A framework checkout with the target ref available (`--src`).
- For an existing deployment, the sibling `.00` HIL worktree as created by adoption
  (preserve it; do not recreate or reattach it during the upgrade).

---

## Procedure

### 1. Run the decision gate

```sh
mddocs/scripts/upgrade-check.sh --src <framework-checkout> --dst <adopter-dir> --against <REF>
```

Read the verdict. If **RE-EXPORT** or **RE-ADOPT**, go to
[the hard-stop path](#hard-stop-path-re-export--carry-the-project-plane). If
**RECONCILE**, resolve the flagged conflicts / namespace issues first. If
**UPGRADE** / **UPGRADE_VALIDATE**, continue.

### 2. Review the delta

Use the gap tool to read the commit range and changed files between your last adopt
and the target:

```sh
mddocs/scripts/framework-gap.sh --src <framework-checkout> --dst <adopter-dir> --against <REF>
```

For every release between your current baseline and the target, read the **Adopter
Impact** class (Transparent / Optional / Required) in the release notes and apply any
`Required` migration notes, oldest to newest.

### 3. Doable upgrade (UPGRADE / UPGRADE_VALIDATE)

1. **Backup** the adopter tree (or operate on a copy; the old working copy stays
   untouched - non-destructive).
2. **Create a fresh export of the target** into a scratch dir:
   ```sh
   ./mddocs/scripts/export-framework.sh --target /tmp/fw-<REF> --flow empty --slug <SLUG>
   ```
3. **Overlay** the framework-managed files that changed (per `upgrade-check.sh`
   `safe_updates` / `to_add` and `framework-gap.sh`) from the fresh export onto the
   adopter tree. **Preserve** the adopter's project plane (`mddocs/projects/`) and
   any adopter-owned files.
4. If **UPGRADE_VALIDATE**, run a security-review over the guardrail/boundary deltas
   and confirm the posture does not degrade before adopting.
5. **Re-run the adapter** (`adopt.sh --target <base> --tool ... --profile ... --regen`
   or `mddocs/scripts/setup/tool-adapter.sh --tool ...`) and MCP wiring if config changed.
   Do not delete or reprovision `.00`; if canonical Pattern H overlay inputs changed,
   refresh `.00/AGENT.md`, `.00/AGENTS.md`, and `.00/opencode.json` in place (the
   existing `.00` stays on its `workspace/owner` branch and customer repos remain
   untouched).
6. **Bump** `framework-version.txt` to the target:
   ```sh
   echo "<TARGET_RELEASE>" > framework-version.txt
   ```
7. **Validate**: `check-env.sh`, mdbook build, the shipped gates; confirm the tree is
   clean and severed (no framework remote/history).
8. Commit as a single **"upgrade to vX.Y.Z"** commit.

### 4. Hard-stop path (RE-EXPORT / RE-ADOPT)

1. Run a fresh export of the latest harness into a **new** working copy (or run
   `adopt.sh` for a fresh adoption, which provisions the new `.00` after repo init).
   Do not run `export-framework.sh` inside the previously-adopted tree.
2. **Export/import the project plane** (`mddocs/projects/`) from the old adopter tree
   into the new one - project docs, context, decisions, evidence, references.
3. **Handle `.00` explicitly (HIL-directed):** keep the old `.01` + `.00` pair intact;
   do not delete, move, reattach, or point the old `.00` worktree at the new repository.
   After the new `.01` exists, provision its own `.00` via the fresh-adoption sequence
   or explicit HIL-directed `./mddocs/scripts/provision-bench.sh --pattern h` from the
   new `.01`; add its `locked: true` bench-registry entry with the real created date.
   Customer repositories/content in the old `.00` are not part of the framework export:
   HIL decides and explicitly directs any copy/move/retirement into the new `.00`; never
   copy customer repos automatically. Keep the old `.00` and old `.01` for rollback
   until HIL confirms the new deployment.
4. Re-apply the tool/adapter (`adopt.sh --tool/--profile` or `tool-adapter.sh`) and MCP
   wiring in the new `.01`.
5. Validate (`check-env.sh`, mdbook build, gates) and confirm severance.
6. Keep the old `.01` + `.00` pair for rollback; retire it only on explicit HIL
   direction (never `git worktree remove` a locked `.00` without written HIL instruction).

---

## Known limitations

- Automated validation (CI `verify`, the export/severing harnesses) covers the
  **adoption surface** (Flow A/B export, re-home, target handling) and the
  **re-export / idempotence guard** (D-7.4). The **cross-version adopter
  "upgrade + reconcile" step** is manual by design (ADR-0015); `upgrade-check.sh`
  is the decision gate that tells you which path to take, but it does not itself
  perform the overlay.
- `upgrade-check.sh` detects *adopter-customized files that changed upstream* and
  *ADR/namespace violations*; it does not prove that a security-review of the delta
  will pass - that is the **UPGRADE_VALIDATE** step.

---

## Rollback

Upgrade is non-destructive by construction (the old working copy is untouched). To
roll back, discard the new working copy and continue from the previous one -
**`framework-version.txt`** must be reverted too.
