---
id: SH-0016-doc
document_type: script-docs
status: active
lifecycle: active
title: Docs/dev toolchain manager (script docs)
domain: Management
category: Architecture
process: toolchain-manage
owner: infra-engineer
allowed_in_adopter_repos: true
related:
  paths:
    - toolchain.sh
    - ../../management/reference/adoption/bootstrap-new-project.md
---

# toolchain.sh

<a href="toolchain.sh" download>Download toolchain.sh</a> · bash · [Bootstrap New Project](../../management/reference/adoption/bootstrap-new-project.md)

Manages the harness's **non-Python** (docs/dev) dependencies - the toolchain analogue of
[python-env.sh](python-env.md). It **validates** what's present and can **install** what's
missing, without forcing installs on an adopter.

The framework's docs and agentic quality gates depend on these tools:
`mdbook` (docs build), `mdbook-mermaid` (diagram renderer), `typos-cli` (spellcheck, used
by `docs-reviewer`), `gh`, `jq`.

- **`--check` (default, read-only)** - validates every tool and reports PASS/FAIL/WARN
  with an install hint for anything missing. It never installs anything.
- **`--install` (opt-in)** - installs missing or older tools via `cargo` or the
  platform package manager (brew on macOS, apt on Linux). Never downgrades newer
  installed tools.
- **`--dry-run`** - shows what `--install` would do without doing it.

```sh
# Validate the toolchain (read-only; the default)
./mddocs/scripts/setup/toolchain.sh --check

# Install what's missing (opt-in, best-effort)
./mddocs/scripts/setup/toolchain.sh --install

# Preview install without side effects
./mddocs/scripts/setup/toolchain.sh --dry-run --install
```

## Pinned versions
Tools are pinned in the script's manifest to match the framework's CI/validation.
A pin is a **minimum/target compatibility version**: an installed version **newer**
than the pin (for example mdBook 0.5.4 vs pinned 0.5.3) is accepted as OK; only an
installed version **older** than the pin is reported for update. `--install` skips
newer/equal tools and never downgrades.

| Tool | Tier | Installer | Minimum/target pin |
|------|------|-----------|--------------------|
| `git`, `jq`, `python3`, `uv` | required | system | - |
| `mdbook` | required | `cargo` | `0.5.3` |
| `mdbook-mermaid` | optional | `cargo` | `0.17.0` |
| `typos-cli` | optional | `cargo` | `1.48.0` |
| `gh` | optional | system (brew/apt) | - |

> **mdbook version:** `mdbook` is pinned to **`0.5.3`** as the standard/minimum,
> matching `.github/workflows/ci.yml`, `phase2-dev-toolchain.sh`, and the
> README's "0.5.x" prerequisite; newer 0.5.x installs are accepted. The
> framework's `check-links.sh` (not `mdbook-linkcheck`) validates internal links
> and stays compatible with mdbook 0.5.x.

> **shellcheck (not managed):** `shellcheck` is an optional shell-script linter
> that adopters/contributors may run alongside `bash -n` (see `CONTRIBUTING.md`
> and the PR template). It is intentionally **not** part of the
> `toolchain.sh` manifest: `--check` does not report it and `--install` does not
> install it, so its presence or absence never blocks or warns during adoption.
> Install it separately if you want it (for example `sudo apt-get install
> shellcheck` on Ubuntu, or `brew install shellcheck` on macOS).

> Optional tools that are managed produce an advisory warning only. `gh` is
> optional and uses the platform package manager (on Linux it may require the
> GitHub CLI apt repository).

```bash
{{#include toolchain.sh}}
```
