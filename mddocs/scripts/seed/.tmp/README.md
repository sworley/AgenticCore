# .tmp - Ephemeral / Scratch Workspace

`.tmp` is this project's **repo-local scratch directory** for ephemeral work. This
tracked README is the durable convention for throwaway inputs/outputs that should never
touch the tracked tree or git history (ADR-0045).

## Purpose

Put work here that you need for the moment but do **not** intend to commit, push, or
ship:

- Scratch notes and working drafts
- Throwaway scripts and one-off analysis
- Experiment / diff output, logs, and test artifacts
- Downloads and files pulled in just for inspection
- Temporary copies of files you are about to transform

## Scope: workspace root only (ADR-0045 D9/D10)

`.tmp` is **`<workspace-root>/.tmp/`** where the workspace root is the repository /
workbench directory (the `.01` management plane or an active bench worktree). There is
**no shared `.tmp` outside the repository** and no cross-workbench `.tmp`. Each
workbench has its own repo-local `.tmp`.

| Location | What it is |
|----------|-----------|
| `<workspace-root>/.tmp/` | The tracked convention. `README.md` is committed; all other `.tmp` content is gitignored. |
| `<workspace>/.tmp/` (outside the repo) | **Not supported** - do not use or create it. |

**Only `.tmp/README.md` is tracked.** Nothing else under `.tmp/` is ever added to
`.git`, and nothing else under `.tmp/` is carried through adoption.

## Standing rule

The standing rule (see `AGENT.md`) is:

> **Ephemeral work stays local** - do throwaway/scratch work in `./.tmp` at the
> project root (gitignored, not `/tmp`), so it never leaks into the tree or history.
> Keep it out of any tracked path. Ephemeral content is scrubbed at session close and
> is never a home for durable material.

Scratch space holds **only** disposable transient work. Durable artifacts belong in a
tracked path, a sanctioned home (`.agents/`, `.core/`, `mddocs/`), or a workbench -
never in `.tmp`. Never place backups, worktrees, or the only copy of a deliverable
here.

## What goes where (contrast)

| Path | Use |
|------|-----|
| `./.tmp/**` | Ephemeral, throwaway. Ignored. Never committed. |
| `./.tmp/README.md` | The durable reference (this file). Committed. |
| tracked paths | Anything you intend to keep, share, or ship. |

## Gitignore contract

`.gitignore` treats `.tmp` as scratch:

```
.tmp/*
!.tmp/README.md
```

So all scratch content under `./.tmp` is ignored, while `README.md` (this reference)
remains tracked.

## Sensitive data

`.tmp` is **not** a safe place for secrets, tokens, credentials, PII, or customer data.
The project's no-secret/no-PII rules apply everywhere, `.tmp` included. If you must
inspect a sensitive value, redact it and clear it immediately; never persist it here.

## Using it

```sh
mkdir -p .tmp                 # on demand; the dir may be absent
cp file.txt .tmp/             # stage throwaway work here
# ... do scratch work ...
ls -A .tmp/                   # review before cleanup
rm -f .tmp/<identified-file>  # remove only identified obsolete scratch items
```

## Scrubbing / lifecycle

- **On demand:** create `.tmp` when needed; it is not required to exist.
- **Session close:** review `.tmp` and remove only identified obsolete scratch items.
  Preserve `.tmp/README.md`, unknown/unregistered paths, and work needed next session
  (ADR-0045 D13).
- **Do not blanket-delete:** never run `rm -rf .tmp/*` or a recursive wipe that can
  remove durable/unknown content or a linked worktree.
- **Don't `git clean` blindly:** `.tmp` is ignored; remove its contents explicitly.
- **Don't leave the only copy here:** anything you want to keep belongs in a tracked or
  sanctioned durable home.

## Related

- `AGENT.md` - standing rule: "Ephemeral work stays local"
- `.gitignore` - `.tmp/*` ignore + `!.tmp/README.md` exception
- `mddocs/management/agentic/procedures/session-close-checklist.md` - session-close scrub
- ADR-0045 - workspace root, scratch space, and workbench teardown
