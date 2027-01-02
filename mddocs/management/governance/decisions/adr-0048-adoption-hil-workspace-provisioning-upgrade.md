---
category: Governance
---

# ADR-0048: Adoption-Time HIL Workspace Provisioning and Upgrade Preservation

**Date:** 2026-12-30
**Revised:** 2026-12-30 (pre-release addition to D1: Step 9 commits adoption-generated tracked changes in .01 to leave the working tree clean; untracked customer files are left untouched)
**Status:** accepted
**Supersedes:** -
**Superseded by:** -

## Context

`.00` is the HIL/customer workspace - one half of the harness alongside the `.01`
management plane. It is a long-living git worktree on branch `workspace/owner`,
normally a sibling of `.01` (`<base>.00`). Invariant 7 forbids an agent from
modifying `.00` without explicit per-action HIL instruction, and `.00` is
HIL-owned, locked, and never torn down.

A previous first-startup auto-provision rule (`00c9e33`) told the `.01`
lead-engineer to create `.00` at session open with
`provision-bench.sh --pattern h` when absent. In a fresh Codex adoption this
failed automatic command review: the script creates a sibling worktree outside
the workspace and overlays tracked `AGENT.md`/`opencode.json` via
`skip-worktree` with no backup or SHA256 record. The seeded
`bench-registry.yaml` also pre-registered `.00` with `locked: true` and a
placeholder created date even though `.00` did not exist, compounding the
inconsistent state. The auto-provision exception also contradicted Invariant 7.

Separately, the adopter upgrade runbook's hard-stop RE-EXPORT path re-exports a
fresh harness into a new working copy; an existing `.00` is a worktree linked to
the old `.01` repository, and customer repositories inside `.00` are not part of
the framework export (ADR-0006/ADR-0028). Replacing `.01` without explicit
`.00` handling would break that worktree link or strand customer work.

## Decision

### D1 - Fresh adoption provisions both halves

A fresh adoption (`adopt.sh`) provisions `.01` via `export-framework.sh` first,
then provisions the `.00` HIL workspace as a post-export adoption step (Step 9):

- run the target's `provision-bench.sh --pattern h` only after the repo exists
  (initial commit is present) and after adapter generation;
- refuse to overwrite an existing sibling `.00`;
- verify the worktree/branch and the `hil-assistant` `AGENT.md`/`opencode.json`
  overlays;
- add the `.00` `bench-registry.yaml` entry (`pattern: H`,
  `branch: workspace/owner`, `status: active`, `locked: true`, real `created`
  date) only on success;
- dry-run has zero side effects; failure is a post-export validation failure
  (exit 8) and leaves `.00` absent and unrecorded.

After the registry append, Step 9 cleans the `.01` working tree by committing
adoption-generated tracked changes: it stages only the adoption-managed paths
(`bench-registry.yaml`, `start-opencode.sh`, `start-codex.sh`,
`.opencode/agents`, `.codex/agents`) with `git add -u` (never `git add -A`), so
untracked/customer files - especially Flow B pre-existing customer files - are
never staged. The commit is skipped when there are no tracked changes; commit
failure surfaces as a warning + post-export validation failure. The commit uses
a clear adoption message (`chore: register .00 HIL workspace and finalize
adopter setup [<SLUG>]`). Export also excludes the gitignored
`.envrc`/`.envrc.local` from its tar/manifest copy so Flow B cannot force-track
`.envrc`; `adopt.sh` builds it from `.envrc.template`.

The seed `bench-registry.yaml` records only `.01`, with the real adoption date
(`__EXPORT_DATE__` substituted at export), and `.00` is added only when
provisioning succeeds. No placeholder `YYYY-MM-DD` dates remain.

### D2 - Agents never auto-provision `.00`

The lead-engineer and adopter-root session-open instructions, session-open
checklist, `bench-status.sh` NOTICE, and bench-model/runbook docs do not tell
an agent to create `.00` on first startup. A fresh adoption creates `.00` via
the HIL-run `adopt.sh`; for existing/partial trees without `.00`, absence is an
advisory surfaced to the HIL, and provisioning is an explicit HIL action (or
explicit per-action HIL direction to the agent). This preserves Invariant 7 and
`.00`'s HIL-owned status.

### D3 - Pattern H overlay backup and SHA256 journal

`provision-bench.sh --pattern h` saves restricted backups of the original
`AGENT.md` and `opencode.json` under `.bench/overlay-backup/` (mode 700 dir,
mode 600 files) and writes a SHA256 journal recording original and overlaid
hashes before/after the overlay. This gives the overlay an auditable,
recoverable record.

### D4 - Upgrade preservation of `.00`

An in-place adopter upgrade (`UPGRADE` / `UPGRADE_VALIDATE`) operates on `.01`
and preserves the existing `.00` worktree and customer repos; it never deletes,
recreates, or reprovisions `.00`. If canonical Pattern H overlay inputs changed,
the `.00` overlay is refreshed in place via the documented refresh procedure.

For the hard-stop `RE-EXPORT` / `RE-ADOPT` path:

- keep the existing `.01` + `.00` pair intact for rollback; do not delete,
  move, reattach, or point the old `.00` worktree at a new repository;
- a fresh export/new `.01` gets its own `.00` only via the fresh-adoption
  sequence or explicit HIL-directed `provision-bench.sh --pattern h`;
- customer repositories/content in the old `.00` are not part of the framework
  export and must not be copied into the new `.00` without explicit per-action
  HIL direction; HIL decides the migration/retirement of the old pair.

`upgrade-check.sh` surfaces `.00` presence/guidance alongside its verdict so the
operator sees the preservation/rollback rule at the decision point.

## Consequences

- Fresh adoption produces both `.01` and `.00` without any agent command
  needing Codex automatic review approval.
- `.00` remains HIL-owned and Invariant 7 holds: no agent auto-provisions or
  modifies `.00`.
- Registry dates are real; no placeholder `.00` entry is seeded before
  provisioning.
- Pattern H overlays are recoverable and auditable via the restricted backup +
  SHA256 journal.
- Upgrade guidance preserves customer work and rollback safety: in-place
  upgrades refresh `.00` in place; hard-stop re-exports keep the old pair intact
  and require HIL direction for the new `.00` and customer repos.

## Alternatives considered

- **Keep first-startup agent auto-provisioning** - rejected: violates Invariant 7,
  triggers Codex automatic-review denial for out-of-workspace writes/overlays, and
  makes first session open depend on privileged agent action.
- **Provision `.00` inside `export-framework.sh`** - rejected: export creates the
  repository/initial commit; `.00` is a worktree of that repository and belongs in
  the HIL-run adoption sequence after export, not in the export/severance tooling.
- **Give the agent broader permissions or add an approval bypass** - rejected:
  the block is a symptom of the wrong owner/sequence, not a permission gap.
