---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Delivery
purpose: Running draft of the next release notes
---

# Unreleased - Next Release Notes (running draft)

Running candidate material for the next baseline release. This is the single
source of truth for what will ship. Formal release notes are written to
`mddocs/management/delivery/releases/vX.Y.Z.md` at release time (see
[`mddocs/management/delivery/release-process.md`](../release-process.md)).

**Last release:** `v1.1.0` (2026-12-12).

Candidate material is gathered here across sessions - append `[type] short description`
entries at session close. The next release notes (v1.2.0, a MINOR release) will be seeded at release time.

> **Release classification:** the next release is expected to be a **MINOR** (`v1.2.0`)
> per [ADR-0039](../../governance/decisions/adr-0039-release-versioning-policy.md) unless
> a MAJOR trigger emerges (a removed public interface, a breaking change without a
> migration path, or a full-reconciliation architecture boundary). The exact version
> number is confirmed by baseline-steward at release Step 1 (G-1).

## Candidate entries (v1.2.0)

- `[feat]` Additive per-file project-context recovery + disposition contract
  (`migrate-projects.py --mode recover`, AC-0028) - copies missing files inside an
  already-existing project context, records a per-path disposition
  (`verified copy` | `already present` | `explicitly excluded` | `pending
  inspection` | `HIL decision required`), and escalates genuine policy boundaries
  to the HIL (ADR-0043 D5) instead of refusing at a category level.
- `[feat]` Project-context assurance/certification contract - verify-before-trust
  (ADR-0044, AC-0029) - a certified, content-unchanged context migrates as a
  trusted bundle; uncertified or changed content is surfaced to the HIL. Adds the
  `assurance` field contract + per-path manifest (metadata-standard §11), the
  `--certify-bundle` hybrid backfill, and the sanctioned-remote single trust
  anchor for `main` (`agenticcore.allowedPushRemotes`).
- `[feat]` Workspace scratch-space boundary + worktree-teardown enforcement
  (ADR-0045, AC-0030) - defines the workspace root as the `.01` management-plane
  directory, reconciles the `.tmp` scratch convention (no shared `.tmp` outside
  the repo), adds a session-close `.tmp` scrub, and adds a PreToolUse guard that
  blocks `git worktree remove` on `locked` benches. ADR-0045 supersedes
  ADR-0001 (forward-only, ADR-0035).
