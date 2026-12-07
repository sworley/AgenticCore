---
document_type: index
status: active
lifecycle: active
primary: true
domain: Management
category: Reference
purpose: Home for recurring Q&A distilled into traceable answers
---

# FAQ

Recurring questions from working sessions, distilled into short, traceable answers.
Each entry links back to the canonical ADR / runbook / onboarding page that
authoritatively governs the topic, so the answer is never a substitute for the
source of truth.

## Authoring Convention

Each FAQ page follows the same shape:

1. **Question** - the question as raised in session, verbatim or lightly paraphrased.
2. **Answer** - a concise, accurate answer (aim for a few sentences to one short
   section).
3. **Canonical reference(s)** - relative links to the authoritative doc(s).
4. **Provenance** - the session and date the Q&A came from, so answers stay
   traceable.

Create a page per recurring topic. Add the entry to this index and register the
page in [`../SUMMARY.md`](../../../SUMMARY.md) under **# FAQ**.

## Topics

| Topic | Page |
|---|---|
| How is the project workspace managed? | [Workspace Management](../../operations/procedures/workspace-management.md) |
| How do I quickly get oriented with the framework? | [Orientation](../adoption/orientation.md) |
| How do diagrams render and how do I build the docs? | [Docs Build](../../operations/procedures/docs-build.md) |
| Which git hosts does the workspace sync support? | [git-sync Hosts](../../operations/procedures/git-sync-hosts.md) |
| How is web access restricted? | [Web Access Guardrails](../../security/guardrails/web-access-restriction/web-access-guardrails.md) |
