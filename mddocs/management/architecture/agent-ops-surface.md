---
document_type: runbook
status: active
lifecycle: active
primary: true
domain: Management
category: Architecture
purpose: How to run and read the Agent-Ops observability surface (ADR-0037)
---

# Runbook: The Agent-Ops Surface

> Decision basis: [ADR-0037](../governance/decisions/ADR-0037-agentic-operations-framework.md).
> Rubric: [Agent Capability Maturity Rubric](agent-maturity-rubric.md).

This runbook covers how to **run** the Agent-Ops observability surface and how
to **read** its output. It is the operational counterpart to the maturity rubric:
the rubric says what an agent *can* do; the Agent-Ops surface measures how
reliably it actually *does* it.

## 1. What the surface is

Agent-Ops derives reliability metrics from the **Canonical Event Log**
(`_scratch/events/*.jsonl`, gitignored) written by `runtime/events.py`. These
metrics are the operationalization of the whitepaper's "comprehensive evaluation"
and "Agent Ops" requirements.

Two distinct surfaces, intentionally split:

| Tool | What it runs | Fails? | Use |
|---|---|---|---|
| `mddocs/scripts/check-agent-ops.sh` | **Live** event log | **Never** (report-only) | Day-to-day on-demand observability |
| `mddocs/scripts/check-agent-ops-gate.sh` | A **committed deterministic fixture** | **Yes** (exit 1 on drift) | CI regression guard |
| `mddocs/scripts/setup/model-distribution.sh --review` | Resolved profile | **Never** | Prints the resolved profile **plus** its Agent-Ops metrics |

> The threshold *enforcement* gate (fail a merge on a breached SLI) is still
> **deferred** until SLIs are stable from real data. `check-agent-ops.sh` is
> advisory; `check-agent-ops-gate.sh` is a **regression** gate, not an SLI gate.

## 2. The metrics

All metrics are grouped by **(backend, profile)** - so a DeepSeek run
(`openai-medium` on Chat Completions) and a ChatGPT run (`openai-reasoning` on
the Responses API) appear as separate side-by-side groups.

| Metric | Signal (event field) | Meaning |
|---|---|---|
| `tool_error_rate` | `tool_result.is_error` / tool results | How often tool calls come back as errors |
| `offload_rate` | `tool_result.offload_ref` present / tool results | How often outputs spill to scratch (context pressure) |
| `verification_pass_rate` | `verification_eval` `passed` / evals | How often Prompt IR verification criteria are satisfied |
| `reasoning_escalation_rate` | `verdict_on_failure: block` evals that failed / block evals | How often the model needs reasoning re-armed to fix a block-criteria failure |
| `hard_violation_count` | count of `hard_violation` events | Security/permission invariants triggered (secret-scan, permission gate) |

### Reading `[WARN]` / `[ALERT]`

Each metric line carries a suffix when it breaches its threshold:

- **`[WARN]`** - above the provisional warn threshold; worth attention.
- **`[ALERT]`** - above the provisional alert threshold; actionable.
- **no suffix** - within limits.

Direction matters: most metrics breach **high** (higher rate = worse), but
`verification_pass_rate` breaches **low** (lower rate = worse).

## 3. Running the on-demand report

Requires the runtime package (`profiles.yaml` + a set-up Python env with
`jsonschema` and `PyYAML`).

```bash
# After a session, from the repo root:
./mddocs/scripts/check-agent-ops.sh

# Only the summary (group + event counts), no per-group detail:
./mddocs/scripts/check-agent-ops.sh --summary-only

# Point at a specific event-log directory:
./mddocs/scripts/check-agent-ops.sh --events /path/to/events

# Apply per-backend/per-profile SLI overrides (see §5):
./mddocs/scripts/check-agent-ops.sh --slis ./slis.yaml
```

Example output:

```
==> Agent-Ops [openai_responses / openai-reasoning]
  tool_calls:              4
  tool_error_rate:         25.0% [ALERT]
  offload_rate:            25.0% [WARN]
  verification_pass_rate:  66.7% [WARN]
  reasoning_escalation:    50.0% [WARN]
  hard_violation_count:    1 [ALERT]

==> report-only (provisional SLIs; no gate enforced)
```

It always exits `0` - report-only. If a line in the event log violates the
canonical schema, the report also prints a `schema-validity: N violation(s)`
advisory block (it never drops the log silently).

## 4. The regression gate (CI)

The deterministic gate replays a **committed** fixture
(`tests/fixtures/agent-ops/golden-events.jsonl`) and asserts the metrics still
match the golden snapshot (`golden-metrics.json`). It **fails** (exit 1) on
drift in the metrics aggregator, the canonical schema, or the fixture - this is
regression protection, not live measurement.

```bash
./mddocs/scripts/check-agent-ops-gate.sh            # PASS / FAIL
./mddocs/scripts/check-agent-ops-gate.sh --quiet    # failures only
```

It is wired into `.github/workflows/ci.yml` (framework-only; excluded from the
adopter export). It ships to adopters as a self-contained regression guard.

## 5. Thresholds (SLIs) and per-profile calibration

### What is an SLI?

An **SLI (Service Level Indicator)** is a measurable reliability metric derived
from the Canonical Event Log, aggregated per `(backend, profile)` group so
cross-backend A/B comparison is clean. Each SLI has a **provisional** `warn` and
`alert` threshold; exceeding one shows a `[WARN]`/`[ALERT]` marker in the
report, but does **not** fail the run (report-only until you promote it to a gate).

| SLI | Definition | Bad direction |
|---|---|---|
| `tool_error_rate` | tool results with `is_error` / tool results | high |
| `offload_rate` | tool results with `offload_ref` / tool results | high |
| `verification_pass_rate` | `verification_eval` passed / total | low |
| `reasoning_escalation_rate` | block-criterion evals that failed / block-criterion evals | high |
| `hard_violation_count` | count of `hard_violation` events | any (> 0 is actionable) |

The derivations are defined in `runtime/eval.py` (`compute_metrics`). The
thresholds are **provisional** (ADR-0037 #4) and are a starting point, not a
verified target - recalibrate per backend/profile once you have real data
(see the calibration loop below).

The global thresholds live in `runtime/eval.py` (`SLIS`) and are **provisional**:
they are a starting point, not a verified target. To calibrate **per
backend/profile** (once you have real data), copy the template and override:

```bash
cp slis.yaml.example slis.yaml
./mddocs/scripts/check-agent-ops.sh --slis ./slis.yaml
```

```yaml
# slis.yaml (see slis.yaml.example)
overrides:
  openai_responses:
    openai-reasoning:
      tool_error_rate:            { warn: 0.05, alert: 0.10 }
  deepseek:
    openai-medium:
      tool_error_rate:            { warn: 0.12, alert: 0.25 }
```

A metric you omit keeps the global default. Overrides merge, so you can set just
`warn` and inherit `alert`.

## 6. Viewing vs sharing - the privacy-safe export

The **event log** is private: it carries tool outputs, reasoning items,
verification-criterion text, session IDs, and file paths. It is gitignored
(`_scratch/events/`) and must **never** be committed or shared.

For **stable-SLI calibration** from a disconnected adopter repo, use the
**privacy-safe metrics snapshot** - aggregate rates/counts only, no content:

```bash
./mddocs/scripts/check-agent-ops.sh --export snap.json   # write a file
./mddocs/scripts/check-agent-ops.sh --export -           # print to stdout
```

The snapshot (`runtime.eval.export_snapshot`) contains only `backend`, `profile`,
counts, and rates - **no** tool output, reasoning, criterion text, session IDs,
or file paths. It includes the denominators (`tool_results`, `verification_evals`,
`block_evals`) so a downstream aggregator can weight and derive distributions
across many adopted runs.

### The SLI feedback loop (disconnected adoption)

Because an adopter repo is **severed** from the framework, the framework cannot see
the adopter's raw events. The safe pattern:

1. **Run sessions** in the adopter repo (your work repo, e.g. with
   `--tool codex --profile openai-reasoning`).
2. **Export the privacy-safe snapshot:**
   `./mddocs/scripts/check-agent-ops.sh --export agent-ops-snapshot.json`.
3. **Ship the snapshot, not the log.** The snapshot has no proprietary content, so
   it is safe to attach to a PR/issue, drop in a shared folder, or bundle into a
   calibration collection. Never share `_scratch/events/`.
4. **Aggregate and propose thresholds** with `calibrate-slis.py` (pools counters,
   computes pooled + per-snapshot distributions, emits direction-aware
   `warn`/`alert`). The easiest transport is **open-source-style**: commit the
   proposed `slis.yaml` on a branch off `dev` in the AgenticCore repo and let the
   framework side review/merge - see the
   [adopter runbook](../../reference.architecture/agent-ops-adopter.md). Or set
   `slis.yaml` overrides locally and re-run `--slis` to see the effect.

Because the metrics derive from the **backend-agnostic canonical event log** and
the snapshot ships only aggregates, you get the signal you need to stabilise SLIs
without leaking the substance of the work.

## 7. Quick troubleshooting

| Symptom | Cause / action |
|---|---|
| `Agent-Ops: no events in _scratch/events` | No sessions recorded yet; run a task, then re-run. |
| `[Agent-Ops evaluator unavailable: ...]` | `jsonschema`/`PyYAML` missing. |
| The report shows a `(unset) / (unset)` group | Malformed events lacking `backend`/`profile` tags - fix the writer or the `--export` source. |
| `schema-validity: N violation(s)` | The event log has a non-conforming event; fix the emitter, don't disable the check. |
