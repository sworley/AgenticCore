---
category: Governance
---

# ADR-0041: AWS-Architect Role in the Agentic Operations Framework

**Date:** 2026-12-02
**Status:** proposed

## Context

The framework ships cloud/architecture capabilities through `azure-cloud-engineer`
and `infra-engineer`, but there is no agent specialized for the AWS ecosystem. A
GOVCLOUD-US-preferring AWS subject-matter expert is needed to author AWS reference
architectures and Infrastructure-as-Code, map designs to the AWS Well-Architected
Framework, and - critically - bound designs to the DoD Cloud Computing SRG Impact
Levels (IL2/IL4/IL5/IL6) with Zero Trust (NIST SP 800-207) and least-privilege
guardrails. An AWS-architect with SRE and DevSecOps fluency closes a governance gap:
an AWS-only workload could otherwise be designed without an explicit impact-level
boundary or Well-Architected mapping.

## Decision

Add a new `aws-architect` subagent to the roster:

- **Maturity level / scope:** `L2` / `worker` (settled mapping) - a strategic
  problem-solver that produces its own design plan and holds intermediate state,
  consistent with the other specialist implementers (`azure-cloud-engineer`,
  `infra-engineer`, `security-engineer`).
- **Role body:** `.agents/aws-architect.md`; Prompt IR `.agents/ir/aws-architect.yaml`.
- **Wiring:** `mode: subagent`, model tier `strong` / `reasoning` (ADR-0021),
  `permission.edit: allow`; registered in `_meta.yaml`, `model-profile.yaml`,
  `profiles.yaml`, and the rubric's settled mapping (ADR-0037).
- **Domain:** AWS GovCloud (US)-preferring; per-service DoD SRG authorization
  verification; impact-level boundary mapping (IL2/IL4/IL5/IL6); Zero Trust and
  least-privilege defaults; SRE (SLI/SLO, observability, recovery) and DevSecOps
  (shift-left, IaC scanning, secrets management); Security+ knowledge basis.
- **Boundaries:** never place CUI/NSS data in a commercial or lower-impact
  environment; never default to public endpoints when private endpoints exist;
  security-policy changes require `security-engineer` sign-off.

## Consequences

- Adopters of AWS workloads get a governed, relocation-safe architect role with an
  explicit compliance boundary rather than ad-hoc guidance.
- The rubric's settled mapping and its conformance test grow by one row
  (`test_maturity_rubric.py`), kept in lockstep with the IR and `_meta.yaml`.
- AWS-specific guidance is centralized in one role, reducing overlap with
  `azure-cloud-engineer` (Azure) and `infra-engineer` (deployment execution).

## Alternatives considered

- **Reuse `azure-cloud-engineer`/`infra-engineer` for AWS** - rejected: they are
  platform-specific (Azure/Bicep/ARM) or deployment-focused; neither carries the
  AWS GovCloud + DoD impact-level + Well-Architected specialization.
- **Add an AWS skill instead of an agent** - rejected: the need is a recurring
  architect decision-maker with its own persona, boundaries, and tier, which is
  an agent, not a one-shot skill.
