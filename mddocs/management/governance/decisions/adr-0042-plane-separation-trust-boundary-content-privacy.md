---
category: Governance
---

# ADR-0042: Plane Separation and Trust-Boundary Content Privacy

**Date:** 2026-12-03
**Status:** accepted
**Supersedes:** ADR-0006
**Superseded by:** -

## Context

Adoption surfaced two related gaps that ADR-0006 (external content gate + management /
external plane separation) did not close:

1. **The content-privacy rule was plane-unscoped.** The framework's privacy rules
   ("no PII", "no object GUIDs", "no subscription / tenant IDs", "no real usernames /
   account names / host values") were authored as a single blanket rule with **no plane
   qualifier**. They are correct for the **distribution surface** - the harness ships to
   adopters as a severed, releasable export (ADR-0015), and that surface must be
   privacy-clean. But the **project plane** (`mddocs/projects/<context>/`) is the
   sanctioned home for an adopter's own work-context and provenance documentation, where
   adopter identifiers legitimately live (who authored a document, which template /
   source produced it). Applying the distribution rule there blocked legitimate adopter
   provenance and pushed reviewers into auditing the adopter's access-control posture
   rather than the change under review.

2. **No single authority distinguished a *plane* from a *trust boundary*.** ADR-0006
   defined where content lives (management plane vs. external/customer plane) and how
   external material enters the harness, but there was no clear statement of the **trust
   boundary** - the axis along which content must be sanitized. Adopters were left to
   infer that "a git push" or "content in `.01`" is releasable, which is not true once
   the harness is adopted into a private corporate / customer repo.

This ADR consolidates the plane-separation and external-content-gate model (superseding
ADR-0006) and adds the **trust-boundary content-privacy** rule, so the two axes - *plane*
(where content lives) and *trust boundary* (where content may go) - live in one clean
record.

## Decision

### D1 - Plane separation (carried forward from ADR-0006)

The framework uses a numbered worktree convention. All benches are git worktrees of a
single `.01` git root.

| Plane | Location | Contents | Security posture |
|---|---|---|---|
| Management plane | `.01` git root; worktrees `.00`, `.01`, `.02+` | Tickets, agent definitions, AGENT.md, hooks, scripts, ADRs, runbooks | Maximum - all agentic guardrails apply |
| External / customer plane | Subdirectories within bench worktrees; adopter-internal content | External code, IaC, pipeline configs, adopter project/provenance docs | Read/execute within bench; no infra change without explicit approval |

**Hard boundary.** The management repo's `.gitignore` lists every external repo; external /
customer code cannot enter management git history by accident or agent error.

For an **adopted** harness, the management plane is the adopter's one private repo. The
framework machinery that ships (agent definitions, runbooks, scripts, ADR practice) is the
inherited portion; the adopter's project content is the `.00` / project plane. The
framework's *own* source-of-truth is the **only** open-source surface (ADR-0015 D-1); an
adopted tree is private and is never itself published.

### D2 - External content gate (carried forward from ADR-0006)

The following operations are external content and require security-engineer inspection
before any agent acts on the result:

- `git clone` of an external repository
- `git pull` / `git rebase` against an external upstream
- Package install (`cargo add`, `npm install`, `pip install`, or equivalent)
- URL fetch via WebFetch
- File ingested from outside the collection
- User-supplied text acted on as data
- Third-party API response

### D3 - No git hooks on external repos (carried forward from ADR-0006)

No agent may install, configure, modify, or remove git hooks in any external or customer
repository without explicit written approval from both the delivery team and the customer
(see also Invariant 10).

### D4 - Agent-level enforcement (carried forward from ADR-0006)

Enforcement is at the agent level (guardrail rules), not system-level git hooks, for now.
The model is reversible - implementing system-level hooks later needs no architectural
change.

### D5 - Trust-boundary content privacy (new)

A **plane** is where content lives. A **trust boundary** is where content may go. Two
surfaces follow from the trust boundary:

- **Distribution surface** - content that ships or leaves the repo: the framework-exported
  docs, a contribution submitted upstream, a published/distributed release, or a push to a
  remote other than the sanctioned private remote.
- **Adopter-internal surface** - everything else inside the adopting organization's own
  repo (the project plane and the adopted management plane).

**Identifier rule (boundary-based, not blanket).** UPNs, subscription names, tenant IDs,
and object GUIDs are:
- **Permitted** on the adopter-internal surface **solely** for provenance / attribution
  (who authored a document, which template/source produced it).
- **Prohibited** on the distribution surface - they must be stripped from any content that
  is shipped, contributed upstream, published, or pushed to a remote other than the
  sanctioned private remote.

**Trust-boundary definition.** A remote is a trust boundary when it is **not** the
sanctioned private remote configured for the repo. A push to the sanctioned remote is
**internal** (no stripping). A push to any other remote, a contribution upstream, or a
framework export is **external** (strip adopter identifiers).

### D6 - Absolute prohibited content (independent of plane)

Secrets, credentials, tokens, CUI (Controlled Unclassified Information), encrypted /
restricted content, and any classified or classification-marked data never belong in the
repo, in **any** plane (ADR-0016). If content is marked CUI or carries a classification
marking, it does not belong in the repo at all. This is absolute and is not qualified by
surface or boundary.

### D7 - Reviewer scope and role (plane-aware)

- **Reviewer scope is the change, not the adopter's posture.** A security-reviewer must
  not audit the adopting organization's broader access-control posture - it must not demand
  proof that "no backups exist", "no one else has repo access", or that a corporate
  authority personally confirms a record. A finding must name a concrete defect in the
  change under review; an inability to prove a negative about the environment is **not** a
  finding. Content that stays within the sanctioned private remote and the organization's
  own boundary is a governance matter for the HIL, not a release gate.
- **Lead-engineer is a plumbing gate, not a re-auditor.** When `.00` merges content into
  `.01` that the `.00` HIL gate has already reviewed and accepted, the lead-engineer
  validates the **plumbing** of the merge (structure / metadata / plane ownership /
  prohibited-content exclusion) and does **not** re-review or edit `.00`'s accepted
  substance. Substance authority is delegated to `.00`'s HIL gate.
- **Adjudicate, do not relay.** When a reviewer raises a distribution-surface / identifier
  concern against adopter-internal content, the responsible agent applies plane-awareness
  and either accepts with justification or escalates to the HIL with a recommendation; it
  does not echo a `BLOCKED` verdict verbatim without its own synthesis.

## Consequences

**Positive:**
- One authoritative model for plane + trust boundary + content privacy; a reader no longer
  has to reconcile a blanket "no identifiers" rule against the reality that adopters hold
  identifiers for provenance.
- Adopter provenance / attribution is unblocked; the distribution surface stays clean.
- Reviewers stop auditing the adopter's environment; review is scoped to the change.
- `.01` no longer re-litigates `.00`-accepted substance.

**Negative / Trade-offs:**
- The rule is more nuanced than a blanket prohibition, so review requires applying the
  plane/boundary test rather than a single predicate.
- Enforcing the "sanctioned remote" boundary is ultimately a soft (agent-instruction)
  control unless a hard `pre-push` hook is added; see Implementation Notes.

**Neutral:**
- ADR-0006's external-content-gate and no-hooks decisions are carried forward unchanged;
  nothing silently dropped.
- ADR-0015 (adoption / distribution), ADR-0016 (secrets), and ADR-0028 (customer plane
  provisioning) remain the authority for their own scope and are cited, not superseded.

## Implementation Notes

- Agent-body rule text updated to be boundary-based rather than blanket: `docs-reviewer`
  DQ-4, `security-reviewer` Tier-2 data handling + guardrail, `_security-policy.md`
  standing rules (propagated to `AGENT.md` and `.agents/bootstrap/adopter-root-AGENT.md`),
  and `lead-engineer` "Merge & Review-Gate Role" section.
- The "adopter-internal surface may hold identifiers" carve-out is **provenance-only**; it
  does not relax the absolute prohibited-content rule (D6).
- Hard boundary: `.core/hooks/pre-push-sanctioned-remote.py` (installed via
  `.core/scripts/install-git-hooks.sh`) aborts a push whose resolved target remote is not the
  repo's sanctioned remote (`origin`, plus any remote on the `agenticcore.allowedPushRemotes`
  git config allowlist). It **fails closed**: if no sanctioned remote is declared at all (no
  `origin`, no allowlist), any push is blocked with declaration guidance. A blocked push may be
  performed with `git push --no-verify` as an explicit deliberate override. The standard
  inception flow (`git remote add origin <url>` then `git push -u origin`) is unaffected
  because `origin` is declared before the first push. This is the hard complement to the soft
  (agent-instruction) boundary rule. See Invariant 9 (no credentials in remote URLs) and
  ADR-0006 D4.

## Related

- [ADR-0006: External Content Gate Scope](../../../adr/adr-0006-external-content-gate-scope.md) - superseded by this ADR
- [ADR-0015: Framework Distribution and Adoption Model](../../../adr/adr-0015-framework-distribution-adoption-model.md) - distribution surface, adoption model
- [ADR-0016: Agentic Toolchain Secret Management](../../../adr/adr-0016-agentic-toolchain-secret-management.md) - absolute prohibited content (D6)
- [ADR-0028: Customer/Project Plane Provisioning](../../../adr/adr-0028-customer-plane-provisioning.md) - clone into `.00`, gitignore in `.01`
- [ADR-0035: ADR Evolution](adr-0035-adr-evolution-forward-only-supersede.md) - this ADR's supersession convention
