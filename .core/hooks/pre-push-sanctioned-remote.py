#!/usr/bin/env python3
# hook-class: git
"""
pre-push-sanctioned-remote.py - git pre-push hook (ADR-0042 trust boundary).

Enforces the ADR-0042 trust boundary: a push is allowed only to a SANCTIONED
remote - the repo's `origin` by default, plus any remote explicitly allowlisted
via the `agenticcore.allowedPushRemotes` git config (a multi-value config key
that accepts remote names or URLs). A push to any other remote crosses the trust
boundary and is BLOCKED, so adopter-internal content / identifiers cannot be
pushed to an unexpected endpoint.

Why this exists (the failure mode):
  The content-privacy rule is boundary-based (ADR-0042 D5): adopter identifiers
  are permitted on the adopter-internal surface and must be stripped from the
  distribution surface. That stripping cannot happen at push time, so the
  boundary must be enforced at the push: a push to any remote other than the
  sanctioned one must be prevented rather than trusted. This is the hard
  complement to the agent-instruction rule in the agent bodies, which a push
  produced by a terminal, an editor, or a CI job would otherwise bypass.

Exit conventions:
  0 = the push targets a sanctioned remote (`origin`, or a remote allowlisted
      via `agenticcore.allowedPushRemotes`).
  1 = the push targets a non-sanctioned remote (trust-boundary crossing), OR no
      sanctioned remote is declared at all (no `origin`, no allowlist) - both
      BLOCKED, with the offending remote / the declaration guidance on stderr.
      The hook fails CLOSED: a push cannot proceed until a sanctioned remote is
      declared, which the standard inception flow satisfies by `git remote add
      origin <url>` before the first push.

Override:
  `git push --no-verify` bypasses this hook, as it does for all pre-push hooks.
  This is the explicit, deliberate escape hatch for a human who has reviewed the
  destination and accepts the boundary crossing.

Configuration:
  git config --add agenticcore.allowedPushRemotes <remote-name-or-url>  # repeatable
  A remote NAMED `origin` is always sanctioned. If you rename or remove `origin`,
  add the sanctioned remote to the allowlist.
"""

import re
import subprocess
import sys


def git(*args):
    """Run `git args`, return (returncode, stdout, stderr)."""
    try:
        p = subprocess.run(["git"] + list(args), capture_output=True, text=True)
        return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()
    except OSError as exc:  # pragma: no cover - git unavailable
        return 127, "", str(exc)


def remote_url(name):
    """Return the configured URL for a named remote, or None."""
    rc, out, _ = git("remote", "get-url", name)
    return out if rc == 0 else None


def normalize(url):
    """Normalize a git URL to a comparable (host, path) tuple, honoring
    https, ssh://, and scp-like `git@host:path` forms. Returns a string key."""
    if not url:
        return None
    url = url.strip()
    # Prefer host:path regardless of scheme/user.
    host = None
    path = None
    # scp-like: user@host:path (e.g. git@github.com:sworley/AgenticCore.git)
    m = re.match(r"^[^@/]+@([^:/]+):(.+)$", url)
    if m:
        host, path = m.group(1), m.group(2)
    else:
        # scheme://user@host/path  or  scheme://host/path
        m = re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://([^/@]+@)?([^/:]+)(?:[:/](.*))?$", url)
        if m:
            host = m.group(2)
            path = m.group(3) or ""
    if host is None:
        # Not a URL we can parse; use the literal (minus trailing slash).
        return url.rstrip("/").lower()
    host = host.strip().lower()
    path = (path or "").strip().rstrip("/")
    if path.endswith(".git"):
        path = path[:-4]
    return (host, path)


def sanctioned_set():
    """Return the set of normalized URLs that are sanctioned push targets."""
    allowed = set()
    # Always the repo's origin remote.
    origin = remote_url("origin")
    if origin:
        n = normalize(origin)
        if n:
            allowed.add(n)
    # Config allowlist - remote names or URLs.
    rc, out, _ = git("config", "--get-all", "agenticcore.allowedPushRemotes")
    if rc == 0 and out:
        for value in out.splitlines():
            value = value.strip()
            if not value:
                continue
            # If the value names a configured remote, resolve its URL.
            resolved = remote_url(value)
            if resolved:
                n = normalize(resolved)
                if n:
                    allowed.add(n)
            n = normalize(value)
            if n:
                allowed.add(n)
    return allowed


def main():
    # pre-push args: <remote-name> <remote-url> [<local-ref> <local-sha> <remote-ref> <remote-sha> ...]
    remote_name = sys.argv[1] if len(sys.argv) > 1 else ""
    target_url = sys.argv[2] if len(sys.argv) > 2 else ""
    # Drain stdin (the per-ref lines) so git never blocks on a full pipe.
    try:
        for _ in sys.stdin:
            pass
    except Exception:
        pass

    allowed = sanctioned_set()
    if not allowed:
        # No sanctioned remote declared (no `origin`, no allowlist). Fail CLOSED:
        # with no declared boundary, ANY push is unverifiable, so block it and tell
        # the operator how to declare the sanctioned remote. The standard inception
        # flow (`git remote add origin <url>` then `git push -u origin`) sets origin
        # before the push, so it passes. Only the "push to a bare URL before naming
        # a remote" pattern is now forbidden.
        print(
            "pre-push: BLOCKED - no sanctioned remote declared (ADR-0042).\n"
            "  The repo has no `origin` and no `agenticcore.allowedPushRemotes` entry,\n"
            "  so the trust boundary cannot be verified. Declare the sanctioned remote\n"
            "  before pushing:\n"
            "      git remote add origin <your-private-repo-url>\n"
            "  or allowlist it:\n"
            "      git config --add agenticcore.allowedPushRemotes <remote-name-or-url>\n"
            "  Then retry. To bypass deliberately:  git push --no-verify",
            file=sys.stderr,
        )
        return 1

    target = normalize(target_url) or target_url
    if target in allowed:
        return 0

    print(
        "pre-push: BLOCKED - trust-boundary crossing (ADR-0042).\n"
        f"  Pushing to remote '{remote_name}' -> {target_url}\n"
        "  This is not the sanctioned remote. Adopter-internal content must not be\n"
        "  pushed across a trust boundary. To allow this destination, add it to the\n"
        "  allowlist:\n"
        "      git config --add agenticcore.allowedPushRemotes <remote-name-or-url>\n"
        "  Or, if you have reviewed the destination and accept the boundary crossing,\n"
        "  use:  git push --no-verify",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
