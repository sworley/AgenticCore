---
document_type: reference
status: active
lifecycle: active
primary: true
domain: Management
category: Reference
purpose: Adopter-side guide to the Agent-Ops surface, SLI contribution, framework updates
---

# Runbook: Agent-Ops for Adopters

> Adopter-facing companion to the [Agent-Ops Surface runbook](../../architecture/agent-ops-surface.md).
> Model: [ADR-0015](../../../adr/adr-0015-framework-distribution-adoption-model.md).

This is the adopter's view of the Agent-Ops surface, the **contribute-back**
flow, and how to **pick up framework updates**. If you are the framework
maintainer, start with the surface runbook instead; this one is for the
**severed adopter** operating from its own repo.

## 1. Run the surface in your adopter

You adopted with e.g. `--tool codex --profile openai-reasoning`. After a session
recording events, run the on-demand report (report-only, exits 0):

```sh
./mddocs/scripts/check-agent-ops.sh            # grouped metrics + WARN/ALERT
./mddocs/scripts/check-agent-ops.sh --summary-only
./mddocs/scripts/check-agent-ops.sh --slis ./slis.yaml   # apply your overrides
```

Event logs live in `_scratch/events/` (**gitignored**, never committed). For a
regression guard on the framework's own metrics logic, `check-agent-ops-gate.sh`
replays a committed fixture and fails on drift.

## 2. Read vs share (privacy boundary)

| Artifact | What it carries | Share? |
|---|---|---|
| `_scratch/events/*.jsonl` | Tool outputs, reasoning, criterion text, session IDs, file paths | **Never** |
| `check-agent-ops.sh --export snap.json` | Aggregate rates/counts only, per (backend, profile), with denominators | **Safe** |

The **event log is private** and must not leave your machine or be committed.
The **privacy-safe export** is the only thing safe to share (see the surface
runbook for the full field list).

```sh
./mddocs/scripts/check-agent-ops.sh --export agent-ops-snapshot.json
```

## 3. Contribute SLIs back (open-source-style)

Calibration data flows the same way you already move design state between
systems: **commit a file on a branch off `dev`** in the AgenticCore repo. The
framework side (the design system) reviews it.

1. Aggregate your snapshots into a **proposed `slis.yaml`**:

   ```sh
   mddocs/scripts/calibrate-slis.py --dir <your-snapshots-dir> \
       --out ./proposed-slis.yaml
   ```

   It pools counters across snapshots, computes pooled + per-snapshot
   distributions, and emits direction-aware `warn`/`alert` thresholds. The output
   is a **PROPOSAL**, clearly marked - review and adjust before committing.

2. On the **AgenticCore** checkout (where you adopt from), create a branch off
   `dev` and commit the proposal:

   ```sh
   cd <agenticcore-checkout>
   git switch -c <slug>/slis-proposal dev
   # drop proposed-slis.yaml (or a written-up .md) in, then:
   git add proposed-slis.yaml
   git commit -m "propose per-profile SLIs from <backend> data"
   git push -u origin <slug>/slis-proposal
   ```

3. The framework maintainer reviews, sets it as the default `slis.yaml` (or
   documents the accepted thresholds), and merges.

This is intentionally the **same pattern as the other branches you carry** - a
branch off `dev` is the transport. No snapshot pipeline, no proprietary content
leaves your work system.

## 4. Pick up framework code updates (delta-aware)

`.`md` files carry proposals/decisions, but **not code** (`runtime/`, `schemas/`,
`mddocs/scripts/`). The framework repo is **severed and baseline-versioned** -
there is no in-place patch (ADR-0015), so code changes arrive the same way they
always have: pull the framework checkout and **re-adopt**.

To make the re-adopt delta-aware, the export now records a `source_commit` in
`framework-version.txt` (the framework commit the adopter was created from). The
**gap tool** tells you exactly where you last ran from and what changed since:

```sh
mddocs/scripts/framework-gap.sh --src <agenticcore-checkout> --dst <your-adopter>
# Defaults to comparing against `main` (the properly-adopted/released baseline).
# For branch development/testing, compare against a specific branch:
mddocs/scripts/framework-gap.sh --src <agenticcore-checkout> --dst <your-adopter> \
    --against feat/provider-agnostic-model-profiles
```

It reports:
- the baseline (last adopt) and target commit, and how many commits behind you are;
- the commit range and the **changed files** to reconcile (e.g. `A mddocs/.../agent-ops-surface.md`, `M runtime/eval.py`);
- a one-line verdict, and a JSON mode (`--json`) for scripting.

Then:

```sh
# In the AgenticCore checkout:
git pull                       # get the latest framework changes
# Re-adopt into a fresh working copy (ADR-0015; never export in-place):
mddocs/scripts/export-framework.sh --target <new-adopter> --flow empty --slug <SLUG> [--tool codex --profile openai-reasoning]
```

Reconcile the changed files from `framework-gap.sh` against your adopter's
customizations (see the [Adopter Upgrade Runbook](adopter-upgrade.md) for the
full delta/reconcile procedure).

> The gap tool does not and cannot apply a git patch across the severed trees -
> the adopter has no framework ancestry, so `git diff`/`apply` won't apply. It
> tells you the **delta**; the re-adopt + reconcile is the mechanism.

## 5. Quick reference

| Task | Command |
|---|---|
| Report current metrics | `./mddocs/scripts/check-agent-ops.sh` |
| Privacy-safe snapshot | `./mddocs/scripts/check-agent-ops.sh --export snap.json` |
| Propose `slis.yaml` from snapshots | `mddocs/scripts/calibrate-slis.py --dir <snaps> --out proposed-slis.yaml` |
| Adopter dependency CVE scan (run in your CI) | `./mddocs/management/tooling/scripts/check-cve-adopter.sh --check` |
| See your framework delta | `mddocs/scripts/framework-gap.sh --src <fw> --dst <adopter>` |
| Release upgrade | see [Adopter Upgrade Runbook](adopter-upgrade.md) |
