---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Delivery
purpose: Running draft of the next release notes
---

# Unreleased - Next Release Notes (running draft)

Running candidate material for the next baseline release. This is the single
source of truth for what will ship. Formal release notes are written to
`mddocs/management/delivery/releases/vX.Y.Z.md` at release time (see
[`mddocs/management/delivery/release-process.md`](../release-process.md)).

**Last release:** `v0.9.0` (2026-11-29).

Candidate material is gathered here across sessions - append `[type] short description`
entries at session close. The next release notes (v1.0.0, a MAJOR release) will be seeded at release time.

> **Release classification:** this release is a **MAJOR** (`v1.0.0`) per
> [ADR-0039](../../governance/decisions/adr-0039-release-versioning-policy.md) - the
> provider-agnostic model-profile + Agent-Ops decouple (ADR-0038 + ADR-0037) is a
> deliberate architecture boundary requiring full adopter reconciliation. The
> exact version number is confirmed by baseline-steward at release Step 1 (G-1).

## Candidate entries (provider-agnostic-model-profiles branch)

- [feature] Provider-agnostic model profiles (decouple). 4-layer architecture:
  thin `runtime/` wire adapters, structured Prompt IR, declarative `profiles.yaml`,
  provider adapters. Tier tokens renamed `strong`/`mid`/`cheap` ->
  `reasoning`/`general`/`mechanical`; adds `openai-fast`/`openai-medium`/
  `openai-reasoning` (Responses API) + `bedrock-claude`; `default_profile:
  openai-medium`. **Adopter impact (Optional):** the legacy
  `.agents/model-profile.yaml` (`strong`/`mid`/`cheap` placeholders) is still
  honored via `apply_legacy_tier_tokens` and `model-distribution.sh
  --apply/--review/--detect`; migrate to `profiles.yaml` at your convenience.
- [feature] `maturity_level` (`L0`-`L4`) + `scope`
  (`program`/`project`/`routing-planning`/`worker`) are now **required** in every
  Prompt IR (fail-closed; `tests/test_maturity_rubric.py`). **Adopter impact
  (Required for custom IR):** any locally-authored `.agents/ir/*.yaml` must add
  both fields (all 16 shipped IR files are backfilled).
- [feature] Agentic Operations Framework (ADR-0037): L0-L4 capability maturity
  rubric + Level/Scope/Autonomy axes; Agent-Ops evaluation surface on the
  Canonical Event Log.
- [feature] Agent-Ops surface: `check-agent-ops.sh` (on-demand, report-only),
  `check-agent-ops-gate.sh` (deterministic fixture-log regression gate),
  `model-distribution.sh --review` metrics, per-profile `slis.yaml` overrides,
  `calibrate-slis.py` (SLI proposals), `framework-gap.sh` (adopter delta vs
  `source_commit`).
- [behavior] Canonical event log adds `verification_eval` + `hard_violation`
  event types and `backend`/`profile` tags; event logs now write to
  `_scratch/events/` (gitignored); `check-agent-ops.sh --export` produces a
  privacy-safe metrics snapshot.
- [docs] New reference/runbooks: `agent-maturity-rubric.md`,
  `agent-ops-surface.md`, `agent-ops-adopter.md`.
- [feature] `aws-architect` subagent (ADR-0041): AWS GovCloud (US)-preferring
  SME - Well-Architected design, DoD SRG impact-level boundary mapping
  (IL2/IL4/IL5/IL6), Zero Trust (NIST SP 800-207) and least-privilege guardrails,
  SRE and DevSecOps. `L2`/`worker`; added to the rubric settled mapping, IR,
  `_meta.yaml`, `model-profile.yaml`, and `profiles.yaml`.
- [feature] Adopter upgrade decision gate (`upgrade-check.sh`, SH-0053) + rewritten
  adopter upgrade runbook. Upgrading now starts with an **ancestry-based** gate:
  a candidate upgrade must share ancestry with the adopter's baseline
  (`merge-base(baseline,target)==baseline`), else it is a hard stop (`RE-EXPORT`).
  Detects adopter-customized files that changed upstream (`RECONCILE`) and
  guardrail/boundary deltas needing a security-review (`UPGRADE_VALIDATE`), and
  enforces the ADR namespace/plane rule (framework `AC ADR-NNNN` in the management
  plane vs adopter `<PROJECT> ADR-NNNN` in the project plane `mddocs/projects/`).
  **Adopter impact (Required for upgrade):** use `adopter-upgrade.md`; version
  numbers are identifiers only - ancestry decides.
