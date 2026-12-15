# Harness bug — Ambiguous workspace boundaries and unsafe scratch cleanup

**Open for review.** Suggested severity is high because blanket cleanup could erase uncommitted work. Actual data loss is unverified.

## Expected behavior

The workspace root is the Codex launch directory. Resolve scratch space as `<workspace-root>/.tmp/`. Reads outside the root are permitted subject to existing restrictions. Writes outside the root require escalation. Sources — session permissions under “Filesystem sandboxing” and owner clarification on external reads.

Use scratch space for disposable drafts, scripts, downloads, logs and test output. Keep durable work elsewhere. Exclude credentials, personal information and customer data. Preserve the tracked guide and review obsolete files at session close. Sources — `.gitignore` lines 22–29 and `.tmp/README.md` lines 8–20, 49–75 and 86–98.

## Findings

- The scratch guide describes a shared directory above the repository as a workspace location. Following that interpretation can place a deliverable outside the launch directory. Source — `.tmp/README.md` lines 22–39 and the owner’s placement correction.
- The guide attributes a scratch rule to the standing instructions, which omit it. The close checklist also omits scratch review. Compare `.tmp/README.md` lines 41–47 and 91–92 with `AGENT.md` lines 56–63 and Standing Rules.
- The guide says its cleanup preserves the tracked guide. The wildcard selects the guide and visible directories, potentially including linked worktrees. Recursive removal could bypass the required authorization and lock check. Sources — `.tmp/README.md` lines 77–95, `AGENT.md` line 143 and the test below.

## Additional findings from the escalation review

- **Recorded event.** The session used `workspace-write` with an `on-request` approval policy and `user` as the configured reviewer. The assistant requested elevated execution for a parent-directory write. Codex recorded an approval for the matching command, and the command succeeded. The identity of the person or process submitting the approval remains unverified. The records show the escalation path was used. Sources — local Codex session transcript lines 65 and 75–78, and local Codex approval log record 1602687.
- **Assessment.** The escalation was avoidable because the requested document belonged in the writable launch directory. The earlier review labeled that assessment as a confirmed event. The observed events were the request, approval and successful write. Sources — owner clarification on the workspace boundary, session permission profile, and the execution and approval records above.
- **Existing guidance.** The sandbox already requires escalation for writes beyond the writable boundary. The Lead-Engineer instructions establish owner authority and require confirmation for nontrivial irreversible actions. Whether the broader harness already contains a rule against requesting escalation for an inferred external destination remains unverified. If an applicable rule exists, determine why it was missed or failed to apply before adding another. Sources — session permissions under “Filesystem sandboxing,” and `AGENT.md`, “Identity and Working Style” and “Guardrails.”
- **Reasoning effort.** The owner raised a concern about Low reasoning effort. Its contribution to this incident remains unverified. Source — owner feedback during the incident review.

## Read-only reproduction

In a disposable Bash fixture containing the three entries below, preview the cleanup selection with default glob settings.

```bash
printf '%s\n' .tmp/*
```

Observed in the session fixture — the preview selected `.tmp/README.md` and `.tmp/example-worktree` and omitted `.tmp/.hidden`. The directory simulated a worktree. The test verified selection only.

## Recommended fixes and acceptance criteria

- Define workspace root in durable startup instructions. Align the guide and ignore-file comments. Verify that changing directories never changes the resolved root.
- Resolve output paths before requesting escalation. Keep workspace deliverables inside the root. Require explicit owner approval for intentional external writes, including through symbolic links. Test that permitted external reads remain available and a workspace-root request never triggers escalation.
- Keep worktrees outside scratch space. Stop cleanup if a registered worktree is at or below the target.
- Add a session-close preview. Remove only identified obsolete scratch items. Preserve the guide, unknown files and work needed next session. Test hidden entries and verify a second cleanup makes no changes.
