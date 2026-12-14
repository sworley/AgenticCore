#!/usr/bin/env python3
# hook-class: git
"""
pre-push-pr-only.py - git pre-push hook (ADR-0036 dev-strict / ADR-0004 main).

Blocks a DIRECT push to `refs/heads/dev` or `refs/heads/main`, so content lands on
the integration (`dev`) and release (`main`) branches only through a pull-request
merge. This is the agent / local complement to the ADR-0036 branch-protection
ruleset, which (by design) lists an operator bypass actor so the operator is never
locked out; without a local backstop that bypass also lets a shell / editor / CI
`git push origin dev` go straight through. This hook closes that gap.

Why protected:
  - `main` is append-only / merge-only (ADR-0004 / ADR-0036 Ruleset 1).
  - `dev` is the single integration branch; everything lands there via a PR with
    the `verify` status check (ADR-0036 Ruleset 2 `dev-strict`).

Exit conventions:
  0 = no protected ref is being pushed (feature branches, tags, etc.).
  1 = a push targets `refs/heads/dev` or `refs/heads/main` - BLOCKED, with guidance.

Override:
  A deliberate override is `git push --no-verify` (which bypasses all pre-push
  hooks), matching the `pre-push-sanctioned-remote.py` escape hatch. There is no
  separate env/config bypass by default.

Invocation (git pre-push protocol):
  argv = <remote-name> <remote-url> [<local-ref> <local-sha> <remote-ref> <remote-sha> ...]
  stdin = one line per ref: <local-ref> <local-sha> <remote-ref> <remote-sha>
"""

import sys

# The refs that may only be updated via a pull-request merge.
PROTECTED_REFS = {"refs/heads/dev", "refs/heads/main"}
DEV = "refs/heads/dev"
MAIN = "refs/heads/main"


def collect_remote_refs():
    """Return the set of remote refs being pushed, from stdin and trailing argv."""
    refs = set()
    # git feeds the per-ref lines on stdin: <local-ref> <local-sha> <remote-ref> <remote-sha>
    try:
        for line in sys.stdin:
            parts = line.split()
            if len(parts) >= 3:
                refs.add(parts[2])
    except Exception:
        pass
    # Some git versions also pass the ref triples as trailing arguments after
    # <remote-name> <remote-url>; groups of four, remote-ref at offset +2.
    args = sys.argv[3:]
    for i in range(0, len(args) - 2, 4):
        refs.add(args[i + 2])
    return refs


def main():
    remote_name = sys.argv[1] if len(sys.argv) > 1 else ""
    refs = collect_remote_refs()
    blocked = sorted(r for r in refs if r in PROTECTED_REFS)
    if not blocked:
        return 0

    lines = [
        "pre-push: BLOCKED - direct push to a protected branch (ADR-0036 / ADR-0004).",
        f"  Push to remote '{remote_name}' would update: " + ", ".join(blocked),
        f"  '{DEV}' and '{MAIN}' may only be updated via a pull-request merge.",
    ]
    if DEV in blocked:
        lines.append("  'dev' requires the 'verify' status check and a PR (dev-strict ruleset).")
    if MAIN in blocked:
        lines.append("  'main' is append-only / merge-only.")
    lines.append(
        "  Push the branch to a feature ref and open a PR instead. To bypass"
        " deliberately (reviewed):  git push --no-verify"
    )
    print("\n".join(lines), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
