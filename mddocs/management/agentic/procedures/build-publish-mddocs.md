---
document_type: procedure
status: active
lifecycle: active
primary: true
domain: Management
category: Agentic
purpose: Build and publish the mdBook documentation site
---

# Procedure: Build and Publish mdBook

**Purpose:** Build the mdBook documentation locally and validate it through the
repository CI workflow.

**Script:** Manual local build; CI workflow `.github/workflows/ci.yml`
**When to run:** Before any review session; CI runs on pull requests and pushes to `main`

---

## Prerequisites

- `mdbook` installed: `cargo install mdbook`
- `mdbook-mermaid` installed (if diagrams are rendered)
- `mddocs/SUMMARY.md` is up to date with `mddocs/nav.yaml`

---

## Local Build

### Build

```sh
mdbook build mddocs/
```

Output is written to `mddocs/book/` (gitignored).

### Serve locally

```sh
mdbook serve mddocs/
# Open http://localhost:3000
```

Serves with live-reload on file changes.

### Clean build

Use mdbook's own clean; do not delete managed files directly:

```sh
cd mddocs && mdbook clean
cd .. && mdbook build mddocs/
```

---

## CI Validation (`.github/workflows/ci.yml`)

The `verify` job runs on every pull request and on push to `main`. It runs `mdbook
build`, the internal link check, metadata reconciliation, privacy/opencode checks, the
harness CVE scan, bash syntax checks, Agent-Ops gate, the Python unit suite, and the
adopt/provision/export harnesses.

This procedure does not assume a separate Pages deployment workflow or a `.git-ci.yml`
file; publishing (if configured by the adopting repository) is an external
CI/CD/infrastructure concern outside the harness.

To trigger CI validation, branch/push per the repository PR flow - do not push directly
to `main` (PR-only per ADR-0036).

---

## SUMMARY.md Maintenance

`mddocs/SUMMARY.md` is generated from `mddocs/nav.yaml`. Never hand-edit it. Register a
new page in `mddocs/nav.yaml`, then regenerate and verify:

```sh
python3 mddocs/scripts/generate-summary.py
python3 mddocs/scripts/generate-summary.py --check
```

Format of the nav entry:

```yaml
- path: path/to/file.md
  title: Page Title
```

---

## Verification

- [ ] `mdbook build mddocs/` exits 0
- [ ] `python3 mddocs/scripts/generate-summary.py --check` passes
- [ ] `./mddocs/scripts/check-links.sh` passes
- [ ] `mddocs/book/index.html` exists
- [ ] All expected pages present in `mddocs/book/`
- [ ] Mermaid diagrams render correctly (check in browser)

---

## Rollback

Local build: `cd mddocs && mdbook clean`. For a published site or broken change, roll
forward with a fix branch and a HIL-owned PR; never rewrite/force-push `main` or `dev`
(ADR-0004/ADR-0036).
