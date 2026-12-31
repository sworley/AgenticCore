---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Governance
purpose: Worked example of writing an ADR from a real decision
---

# Example: ADR Decision Process

**Scenario:** The team needs to decide whether to change a durable harness behavior.
Shows how a decision moves from question to accepted ADR under the current governance
(ADR-0029/ADR-0035/ADR-0052).

---

## 1. The Question Surfaces

During a session the HIL asks a design question that changes governed behavior -
for example, adding a new MCP service or changing the bench model. The lead-engineer
confirms that it is a decision-bearing change and routes authoring to `docs-engineer`.

If the change would contradict an accepted ADR, stop and surface a supersession or
pre-release correction question to the HIL before drafting (ADR-0035; ADR-0046 D4).

---

## 2. Docs-Engineer Drafts the ADR

Active ADRs live in `mddocs/management/governance/decisions/` (ADR-0029 onward);
historical ADR-0000 through ADR-0028 remain in `mddocs/adr/`. Numbering is the single
flat global sequence, allocated against `dev` (the integration level), never `main`
(ADR-0039).

Docs-engineer:

1. Finds the next free ADR number in
   `mddocs/management/governance/decisions/index.md` / `knowledge-map.md`.
2. Copies the template `mddocs/adr/adr-0000-template.md` to
   `mddocs/management/governance/decisions/adr-NNNN-<short-slug>.md`.
3. Drafts the ADR with Context, Decision, Consequences, and Related sections:

```markdown
# ADR-NNNN: <Title>

**Date:** YYYY-MM-DD
**Status:** proposed
**Supersedes:** -            # or ADR-XXXX if this embodies a prior released decision
**Superseded by:** -

## Context
...
## Decision
...
## Consequences
...
## Implementation Notes
...
## Related
...
```

4. Registers the new page in `mddocs/nav.yaml` and regenerates `mddocs/SUMMARY.md`
   with `python3 mddocs/scripts/generate-summary.py`.
5. If this supersedes a released ADR, records the entry in
   `mddocs/management/governance/decisions/supersession-ledger.yaml` (ADR-0035); if
   this is a pre-release correction, adds a `Revised:` metadata line and a short note.
6. Regenerates `mddocs/management/governance/decisions/knowledge-map.md` with
   `python3 mddocs/scripts/generate-knowledge-map.py`.

Commits the draft on the bench branch.

---

## 3. Lead-Engineer Surfaces for HIL Review

The bench lead relays `branch_ready`; `.01` Lead-Engineer surfaces the branch and ADR
to the HIL:

> "ADR-NNNN proposed - `<title>`. Draft is at
> `mddocs/management/governance/decisions/adr-NNNN-<slug>.md` on branch
> `<branch>`. Ready for your review."

---

## 4. HIL Reviews and Decides

HIL reads the ADR. May push back on options, ask for a tradeoff to be made explicit, or
approve as-is. Docs-engineer applies requested changes.

HIL: *"lgtm"*

---

## 5. ADR Accepted and Merged

On HIL acceptance, `docs-engineer` updates the ADR status to `accepted` (and any
`Revised:` line for a pre-release correction), updates
`mddocs/management/governance/decisions/index.md`, regenerates `SUMMARY.md` and
`knowledge-map.md`, and updates `mddocs/AGENTICCORE_SPEC.md` plus any derived docs in
the same change (ADR-0052).

`.01` Lead-Engineer prepares the PR title/summary; the HIL creates and merges the PR
(`dev`/`main` are PR-only, ADR-0036). The ADR status transition lands with the change.

---

## Key Points

- The ADR is written *before* implementation - it captures the decision, not the result
- Options, tradeoffs, and consequences are recorded explicitly
- HIL feedback is incorporated before LGTM - the ADR reflects the actual decision made
- Status progression: `proposed` -> `accepted` -> `superseded` / `deprecated`; released
  ADRs are never edited in place (ADR-0035)
- New active ADRs go in `mddocs/management/governance/decisions/`; historical records
  stay in `mddocs/adr/`
- The ADR is the durable decision record; the synchronized spec and derived docs follow
  it (ADR-0052)
