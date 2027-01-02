---
category: Governance
---

# ADR-0044: Project-Context Assurance / Certification Contract (Verify-Before-Trust)

**Date:** 2026-12-14
**Status:** accepted
**Supersedes:** -
**Superseded by:** -

## Context

A re-adoption or migration of existing project-context content previously copied
files and reported
**"everything was migrated" / "complete"** without any trust signal. A sanitized
field report archived at tag `archive/fix-friction-on-project-upgrades`
(`ab7b380`; see the supporting evidence in `project-migration-recovery-improvement.md`)
records the failure mode:

- The alternate recovery inventory carried **broad category labels**; "pending
  inspection", "an ownership decision", and "a confirmed rule conflict" were
  collapsed into one retained state, and a complete inventory was described as a
  full recovery.
- No record showed a policy verdict forbidding recovery of the eligible files;
  the held result was a **mix of tool limitations, concrete exclusions,
  conservative review choices, and unresolved intake**, and the agent later
  acknowledged that holding entire categories was its own decision.

The missing piece was not a curation directive but a **trust signal**. There was
no metadata saying "this content was reviewed / verified / security-scanned /
provenance-tracked", and no content-integrity anchor proving that what was being
brought over was *that* reviewed revision. Broad labels were substituted for
evidence.

This ADR follows the **DoD / Security-System-Plan (SSP)** posture: **explicit
deny by default** (nothing is trusted without a reference), **authorization to
operate** (the certification record), **control inheritance** (a certified,
content-unchanged bundle moves as-is because adoption does not change it), and
**re-authorization on change** (any content change invalidates the
certification).

## Decision

### D1 - Assurance (certification) contract

Project-context `index.md` frontmatter carries an `assurance` block:

```yaml
assurance:
  verification: verified | reviewed | not-verified
  reviewed_by: docs-reviewer | security-reviewer | HIL
  review_ref: review-ledger/<id>       # the evidence backing the verdict
  security_scan: clean | scoped | not-scanned
  provenance_ticket: AC-XXXX           # the ticket that admitted the content
```

The assurance record is a **trust anchor**, not a substitute for the absolute
prohibited-content rule (ADR-0042 D6 / ADR-0016). A verdict is only a framework
trust anchor when issued by `docs-reviewer` / `security-reviewer` / HIL (D5).
Adopter self-certification may be used for the adopter-internal surface but is
never a framework-gate trust anchor.

### D2 - Content-integrity anchor (per-path manifest)

Content integrity is anchored by a **context-level per-path manifest** (e.g.
`assurance.manifest.yaml`) that maps each path to its sha256. A certification is
only inheritable while the source content matches the manifest. The migration
tool must hash-compare before trusting; a hash mismatch means "content changed
since certification" and forces re-verification. The manifest verifies the
**whole bundle**, not just the `index.md`.

### D3 - Verify-before-trust rule

An item is adjudicated by its assurance record, not by re-curation:

| Source state | Disposition | Action |
|---|---|---|
| Certified + unchanged (`verification` trusted, hash matches manifest) | `verified copy` / `already present` | Brought over **as a trusted bundle**; no re-adjudication. |
| No assurance / `not-verified` / `not-scanned` | `pending inspection` / `HIL decision required` | Not trusted; surfaced to the HIL with a concrete reason, rule, owner, and way forward. |
| Changed since certification (hash mismatch) | `HIL decision required` | Certification does not inherit over a change; re-verify. |
| Customer's canonical source repo | `explicitly excluded` | Referenced, never copied (ADR-0042 D1 / ADR-0006). |
| Secret / CUI / classified | (prohibited) | Never in any plane (ADR-0042 D6 / ADR-0016). |

### D4 - Tool behavior + hybrid backfill

`migrate-projects.py` (`--mode recover`) implements the D3 trust path for the
additive-recovery flow; the fresh-adoption `adopt` flow is unchanged for existing
callers. **Complete recovery** is reserved for a result in which every required
path is certification-trusted, already present, or has an explicit accepted
disposition.

**Hybrid backfill** - legacy contexts have no `assurance`. The default is
verify-before-trust (uncertified -> surface to HIL). An explicit
**`--certify-bundle`** pass, signed by the HIL, writes the per-path manifest and
stamps the context `index.md` assurance block, marking a known-good set as a
trusted bundle once, so future migrations inherit it. This gives safety by
default and a deliberate one-time path to certify a verified backlog.

### D5 - Certifier scope

Verdicts are trusted as a framework anchor only from `docs-reviewer` /
`security-reviewer` / HIL. An adopter self-certified item is not a framework-gate
trust anchor (it may still be used internally by the adopter).

### D6 - Sanctioned-remote single trust anchor

The `pre-push-sanctioned-remote.py` hook (fail-closed) plus the
`agenticcore.allowedPushRemotes` allowlist is the **single reference point** for
where the management repo on `main` may be pushed. `main` is append-only
(ADR-0004); the allowlist is deliberately constrained to the sanctioned private
reference remote(s). A push to any remote not on the set is blocked; `--no-verify`
is a rare, deliberate override. This address is **internal** (no identifier
stripping, ADR-0042 D5) when the target is the sanctioned private remote.

## Consequences

**Positive:**
- A certified, unchanged bundle moves as-is - no per-item re-adjudication for
  trust-known content - while anything uncertified or changed surfaces to the
  HIL instead of being silently accepted.
- "Complete recovery" is now tied to a real assurance signal rather than an
  inventory count; a broad category label can no longer hold an item without a
  concrete reason, rule, owner, and way forward.
- The confidence gap flagged in the field report is closed with a positive trust
  signal, consistent with ADR-0043 D5 (a guardrail is never the basis for
  removing a legitimate artifact; an uncertified item escalates rather than
  being removed).

**Negative / Trade-offs:**
- Certification is only as good as the discipline that produced it; `review_ref`
  must point at an audit-able evidence record.
- Adds an `assurance` field to the project-context contract and a per-path
  manifest (ceremony) on certified contexts.

**Neutral:**
- ADR-0042 (plane / trust boundary + absolute prohibited content), ADR-0031
  (project-context contract), ADR-0043 (guardrail-never-removes), and ADR-0016
  (absolute prohibited content) remain authoritative for their own scope. This
  ADR **extends** the model; it does not edit ADR-0042 in place (ADR-0035 D2).

## Implementation Notes

- `mddocs/scripts/metadata-standard.md` gains the `assurance` field contract
  (section 11) with its controlled vocabulary; `reconcile-metadata-registry.py
  --check` stays CLEAN.
- `migrate-projects.py` (SH-0055) gains the trust path and the `--certify-bundle`
  backfill, plus regression tests.
- `ac-project-context-migration` skill and `mddocs/management/reference/adoption/
  adopt-project-context.md` document the assurance contract, the verify-before-trust
  rule, and the escalate-to-HIL / guardrail-never-removes behavior.
- The customer's canonical source repo stays out of scope (ADR-0042 D1); this ADR
  governs the curated reference / artifact content, not the customer repo.

## Related

- [ADR-0042: Plane Separation and Trust-Boundary Content Privacy](adr-0042-plane-separation-trust-boundary-content-privacy.md) - plane / trust boundary; D6 absolute prohibited content
- [ADR-0031: Project Contexts and CTX Identifiers](adr-0031-project-contexts-ctx-identifiers.md) - the project-context contract this ADR extends
- [ADR-0043: Adopter-Facing Tooling](adr-0043-adopter-facing-tooling-runtime-context-boundary-control.md) - guardrail-never-removes rule
- [ADR-0035: ADR Evolution](adr-0035-adr-evolution-forward-only-supersede.md) - forward-only / no in-place edit of released ADRs
- [ADR-0016: Agentic Toolchain Secret Management](../../../adr/adr-0016-agentic-toolchain-secret-management.md) - absolute prohibited content
