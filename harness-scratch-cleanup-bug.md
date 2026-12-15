# Harness bug — Scratch cleanup can delete the tracked guide and linked worktrees

**Status** — Open for review. **Suggested severity** — High because the documented cleanup can remove uncommitted work. See the reproduction and impact below.

## Expected behavior

The workspace root provides a shared scratch directory for all benches. A repository can also have its own scratch directory. Only the repository copy of `.tmp/README.md` is tracked. Use local scratch space for disposable drafts, scripts, downloads, logs and test output. Keep durable work elsewhere and exclude credentials, personal information and customer data. Sources — `.tmp/README.md` lines 8–47, 49–75 and 96–98, and `.gitignore` lines 22–29.

At session close, remove obsolete scratch files and retain anything needed for the next session. Worktree removal requires owner authorization and a lock check. Sources — `.tmp/README.md` lines 86–98 and `AGENT.md` line 143.

## Findings

1. The guide says the cleanup pattern preserves the tracked guide. The pattern `.tmp/*` matches the guide itself and any visible worktree directory. Ordinary Bash expansion also skips hidden entries. See `.tmp/README.md` lines 79–95 and the read-only reproduction below.
2. The guide attributes the local scratch rule to the harness instructions. The standing rules omit it, and the session-close checklist omits scratch review. Compare `.tmp/README.md` lines 41–47 and 91–92 with `AGENT.md` lines 56–63 and the Standing Rules section.
3. The guide describes two locations but gives a relative cleanup pattern. Its target depends on the working directory. Compare `.tmp/README.md` lines 22–39 and 77–95.

## Read-only reproduction

In a disposable fixture with a visible guide, a simulated worktree directory and a hidden file under `.tmp`, preview the selection in Bash with default glob settings.

```bash
printf '%s\n' .tmp/*
```

The preview selects `.tmp/README.md` and `.tmp/example-worktree` while omitting `.tmp/.hidden`. This tests selection only. No deletion is needed.

## Potential impact

Applying recursive deletion to the selected paths could erase uncommitted files and bypass the worktree approval process. Shared scratch cleanup could also disrupt another bench. These are inferred risks from the selection above and the ownership rules in `AGENT.md`, Guardrails. Actual data loss is unverified.

## Recommended fixes and acceptance criteria

- Align the guide, standing rules and session-close checklist. Identify the intended scratch root explicitly before cleanup.
- Keep linked worktrees outside disposable directories. Stop cleanup if a registered worktree is at or below the target, including nested worktrees.
- Replace blanket deletion with a preview of individually identified, expired scratch items. Preserve the guide, unknown files, other benches’ files and anything needed next session.
- Test both scratch locations using disposable fixtures. Verify that cleanup preserves protected entries, handles hidden files explicitly and refuses an ambiguous target. Verify that a second run makes no further changes.
