---
document_type: index
status: active
lifecycle: active
primary: true
domain: Management
category: Governance
purpose: Home for architecture decisions, standards, and governed exceptions
---

# Governance

**Top:** [Management plane](../index.md)

**Purpose.** Canonical home for the harness's governing decisions (ADRs),
standards, and governed exceptions/waivers. Active ADRs live under
[`decisions/`](decisions/index.md) (ADR-0029 and later, `primary: true`); the
historical set is the pre-ADR-0029 namespace under `mddocs/adr/`
(`primary: false`). Exceptions and the waiver-log contract are recorded under
[`exceptions/`](exceptions/README.md) per the ADR-0035 forward-only supersede
rule.

## Contents

- [ADR Index (active)](decisions/index.md) - ADR-0029 and later (primary)
- [ADR Index (historical)](../../adr/index.md) - ADR-0000-0028 (historical)
- [Exceptions](exceptions/README.md) - governed exceptions and the waiver log

**Owner:** maintained by the harness. ADR naming/numbering follows ADR-0039;
supersession is machine-checked via `supersession-ledger.yaml`.
