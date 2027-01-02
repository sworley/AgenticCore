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
entries at session close. This running draft is **version-agnostic**: the next version
number is not set here - the release itself determines it at cut time (Step 1 / G-1)
per [ADR-0039](../../governance/decisions/adr-0039-release-versioning-policy.md).
Formal release notes are seeded at release time.

## Candidate entries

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
- `[docs]` Harden the `.core` working-files contract - session-state notes are
  machine-local/gitignored (ADR-0045 D10 clarification, AC-0031); `UNRELEASED.md`
  is the single version-agnostic running release-notes draft (AC-0032); stale
  ADR/taxonomy references and README guidance cleaned (AC-0033); the Decision
  Ledger requirement is enforced + backfilled (AC-0034); worktree-location
  guidance matches peer `<project>.<NN>` benches (AC-0035); and the contract is
  anchored in ADR-0046 Session State and Working-Files Contract D1-D5 (AC-0036).
- `[fix]` Harden `migrate-projects.py` adopt flow for current-layout sources
  (`mddocs/projects/`) and legacy layouts - full coverage preflight report,
  minimal/stable frontmatter repair with malformed-YAML fail-closed and assurance
  manifest invalidation, destination context/nav merge with frontmatter labels
  and old project sub-page links, destination-gate preflight (metadata,
  links/anchors, em-dash, privacy/secret, nav targets) leaving the target
  unchanged on findings, read-only source overlap guard, `--report` for adopt,
  recover non-zero on unresolved holds, and certify-bundle timestamp (AC-0037).
