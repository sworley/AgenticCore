---
name: ac-release
description: Cut and close an AgenticCore framework release under the gated release process - release notes, CHANGELOG, version bump, tag, release branch, and main-to-dev merge-back. Use when cutting or closing a release.
allowed_in_adopter_repos: true
document_type: reference
domain: Management
category: Delivery
---

# Release

Cut and close an AgenticCore release under the gated release process. The
authoritative step-by-step runbook is
[`../../../mddocs/management/delivery/release-process.md`](../../../mddocs/management/delivery/release-process.md).
Release notes live in
[`../../../mddocs/management/delivery/releases/`](../../../mddocs/management/delivery/releases/);
`UNRELEASED.md` there is the version-agnostic running draft (candidate entries only -
the release itself determines the next version number at cut time).

## Roles

- **`.01` Lead-Engineer (`baseline-steward` persona)** - owner/gate. Decides the
  version, the adopter-impact class, and whether to release; sole writer of
  `tasks.yaml` (ADR-0050).
- **release-engineer** - executes the tactical mechanics (branch/tag/merge).

## Workflow

1. Read the release-process runbook (above) for the authoritative steps.
2. Confirm the version (SemVer; a MAJOR is a deliberate boundary per ADR-0039)
   and the adopter-impact class (Required / Optional / Transparent).
3. Sync first if a remote is configured: fetch/update `dev` and `main`. Never cut
   prep from a stale local `dev`/`main`; a remote is optional and HIL-decided
   (ADR-0051).
4. Validate on `dev` before release: `reconcile-metadata-registry.py --check`,
   `check-links.sh`, mdbook build, `bash -n` on scripts, and the adopt/severance
   harnesses. All must pass.
5. G-3 security review - get SECURITY APPROVED (or APPROVED WITH NOTES).
6. Cut `release/v<ver>-prep` from `main` (never from `dev`), then populate it from
   `dev` per ADR-0026: if every commit on `dev` since the last release is
   release-selected, `git merge --no-ff dev`; otherwise cherry-pick only the
   selected tickets' commits. Never rebase.
7. Write `mddocs/management/delivery/releases/<ver>.md`, update CHANGELOG + README, and
   reseed `UNRELEASED.md` for the next cycle (set `Last release: v<ver>`, clear the
   released candidate entries; do not pre-assign a next version). Wire the new note into the
   sidebar: add `<ver>.md` to `mddocs/nav.yaml` under Delivery (newest-first,
   after `Unreleased`), then run
   `python3 mddocs/scripts/generate-summary.py` to regenerate `SUMMARY.md`.
8. Open the release PR to `main`; the HIL merges once the gates pass (PR-only,
   ADR-0036). Push only the prep branch, never `main`.
9. Tag `v<ver>`; cut `release/v<ver>` from the tag.
10. Update README as-built via PR; merge `main -> dev` via the HIL-owned PR;
    mark scoped tickets `released` (`released_in`) in the final PR. Retain
    release/branch records unless the HIL explicitly retires them.

## Reminders

- `main` is append-only, signed, and PR-only (ADR-0036); direct pushes are blocked.
- `dev` is the integration + durability surface, never the release candidate (ADR-0026).
- A remote is optional; local Git is the baseline (ADR-0051).
- If GPG/pinentry times out, surface the error and have the HIL reset the key.
- Merge commits showing "no file changes" is normal.
