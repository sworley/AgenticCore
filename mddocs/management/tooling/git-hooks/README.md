---
id: SDX-006
title: Git Commit Guardrail
document_type: index
status: active
lifecycle: active
domain: Management
category: Tooling
process: secret-scan
owner: security-engineer
allowed_in_adopter_repos: true
---

# Git commit guardrail

**Top:** [Tooling home](../README.md)

**Last updated (UTC):** 2026-10-21T16:57Z (re-adopted 2026-12-08, ADR-0043)

Portable hook source and synthetic tests only. No hook activation is performed
by distributing these files. Python 3 and Git are required.

The `pre-commit` hook scans staged blobs for secrets, credentials, and private
keys, and blocks unsafe path roots (`.codex`, `.mcp`, `.scratch`, `.tmp`,
`.archive`, `.venv`). This is the **source** of the guardrail; it is adopted as
adopter-facing tooling (`runtime_context: adopter`, SH-0037 / SH-0044). In an
adopting project it is installed as that project's `pre-commit` hook. Protected
paths, scanning limits, testing, and recovery are governed by
[`metadata-standard.md` §4.1](../../../scripts/metadata-standard.md) and the
adoption documentation; the absolute prohibited-content rule is **ADR-0016**.
