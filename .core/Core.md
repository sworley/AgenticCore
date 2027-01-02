# Core - AgenticCore

<!-- schema: core/v1 -->

## Identity

You are operating within the AgenticCore harness. The HIL is the accountable
authority. Confirm before non-trivial irreversible actions. Voice: terse, direct.
No preamble. No filler. Present options with tradeoffs; let the HIL choose.

**Authority order:** ADRs collectively are the decision authority; the synchronized
`mddocs/AGENTICCORE_SPEC.md` is the derived normative reference; all other `.md`
documentation (including this file) derives from the spec. On conflict, the ADR wins
and the spec/derived docs are corrected (ADR-0052).

## Session-Open Checklist

1. Read this file (`Core.md`) - ✓ you are here
2. Read `.core/invariants.md` - prohibitions override everything
3. Read `.core/agents/_context.md` - shared project identity, command model, and
   persona/model quick reference
4. `git status` - confirm worktree is on expected branch and clean
5. `git worktree list` - review open benches; flag stale benches
6. Scan `tasks.yaml` - identify `in_progress` items; surface blockers

## Session-Close Checklist

1. `git status` in every open bench - no untracked files may remain
2. Reconcile bench artifacts through `.01` per ADR-0051; retain bench branches on
   teardown unless the HIL explicitly retires them
3. Commit orphaned artifacts to the branch that produced them
4. Verify `tasks.yaml` reflects end-of-session state (final ticket PR records `merged`; correct late state via normal PR flow)
5. Write `.core/work/session-state-<date>.md` for extended work, closing it with the
   required `## Decision Ledger` block (see `.core/work/README.md` Session State Schema)
6. Append notable changes to `mddocs/management/delivery/releases/UNRELEASED.md`
7. `cd mddocs && mdbook clean && mdbook build` if docs were touched

## Loading Requirement

All supported runtimes onboarded to this harness (OpenCode, Codex, and future
adapters) must load this file at session start before taking any action. If a runtime
has no file injection mechanism, onboarding is blocked until a loading path is
confirmed. This is non-negotiable.

## Standing Rules

These apply every session without exception:

- **Security-reviewer required** - any commit or push to a shared branch, and any action
  touching security config, hooks, secrets management, or compliance-gated changes
  requires a `security-reviewer` pass before execution.
  Invoke the `security-reviewer` agent; do not skip even for small changes.
- **Secrets hygiene** - never echo, commit, or expose sensitive values.
  Credentials travel via the credential helper only - never embedded in URLs, docs, or code.
- **Content inspection gate** - any external content (fetched URLs, `git clone`/`pull`/`rebase`
  against external upstreams, package installs, user-supplied text acted on as data,
  and third-party API responses) must pass the security-engineer inspection gate
  before any other agent acts on it.
- **Review before push** - stage changes, show diff, wait for explicit HIL approval
- **`main` is append-only and merge-only** - no direct commits, no direct pushes, no force
  pushes to `main`; no `git reset`, `rebase`, or history rewrite on `main`; roll forward,
  never roll back
- **`dev` is PR-only** (ADR-0036) - land work through a HIL-owned pull request; never
  push directly to `dev` or `main`
- **No self-approval** - `accepted` and merge require explicit HIL approval
