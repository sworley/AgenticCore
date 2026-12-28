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

- **baseline-steward** - owner/gate. Decides the version, the adopter-impact
  class, and whether to release.
- **release-engineer** - executes the tactical mechanics (branch/tag/merge).

## Workflow

1. Read the release-process runbook (above) for the authoritative steps.
2. Confirm the version (SemVer; a MAJOR is a deliberate boundary per ADR-0039)
   and the adopter-impact class (Required / Optional / Transparent).
3. Sync first: `git pull origin dev` - never cut prep from a stale local `dev`.
4. Validate on `dev` before release: `reconcile-metadata-registry.py --check`,
   `check-links.sh`, mdbook build, `bash -n` on scripts, and the adopt/severance
   harnesses. All must pass.
5. G-3 security review - get SECURITY APPROVED (or APPROVED WITH NOTES).
6. Cut `release/v<ver>-prep` from `origin/dev`, then rebase it onto `origin/main`'s
   HEAD (a tag that trails main's HEAD detaches the prep and stalls CI).
7. Curate scope from `dev` (all-selected), write
   `mddocs/management/delivery/releases/<ver>.md`, update CHANGELOG + README, and
   reseed `UNRELEASED.md` for the next cycle (set `Last release: v<ver>`, clear the
   released candidate entries; do not pre-assign a next version). Wire the new note into the
   sidebar: add `<ver>.md` to `mddocs/nav.yaml` under Delivery (newest-first,
   after `Unreleased`), then run
   `python3 mddocs/scripts/generate-summary.py` to regenerate `SUMMARY.md`.
8. Open the release PR to `main`; merge once the gates pass.
9. Tag `v<ver>`; cut `release/v<ver>` from the tag.
10. Update README as-built; merge `main -> dev`; mark tickets `released`.

## Reminders

- `main` is append-only, signed, and PR-only (ADR-0036); direct pushes are blocked.
- If GPG/pinentry times out, surface the error and have the HIL reset the key.
- Merge commits showing "no file changes" is normal.
