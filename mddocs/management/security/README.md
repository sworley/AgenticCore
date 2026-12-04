---
document_type: index
status: active
lifecycle: active
primary: true
domain: Management
category: Security
purpose: Home for trust-boundary guardrails, credential identity, and secret management
---

# Security

**Top:** [Management plane](../index.md)

**Purpose.** Canonical home for the harness's trust-boundary guardrails,
credential identity, and secret-management configuration. These guardrails
implement the predicate rules from ADR-0016 / ADR-0042 and are enforced by
pre-commit/pre-push hooks plus agent standing rules. The content is organized as
guardrails, one directory each.

## Contents

- [Credential Identity](guardrails/credential-identity/index.md) - credential
  identity checks and the guard runbook
- [Secret Management](guardrails/secret-management/index.md) - secret handling
  rules and the `secret-guard` runbook

**Owner:** maintained by the harness.
