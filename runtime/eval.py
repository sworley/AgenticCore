"""Agent-Ops evaluation surface (ADR-0037 Decision B).

Derives reliability metrics from the canonical event log, grouped by
``backend``/``profile`` so cross-backend A/B (e.g. DeepSeek on Chat Completions vs
ChatGPT on the Responses API) is a clean comparison.

Report-only by default: ``report()`` applies the *provisional* warn/alert SLIs but
never fails - it is advisory until the thresholds are promoted to a hard gate.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

# Provisional SLIs (ADR-0037 #4): warn/alert thresholds. Marked provisional and
# to be recalibrated after the first real data and/or per backend/profile.
# Per-backend/per-profile overrides may be supplied via an optional slis.yaml
# (see load_slis / report's ``per_group``) and are merged over these defaults.
SLIS = {
    "tool_error_rate": {"warn": 0.10, "alert": 0.20},
    "offload_rate": {"warn": 0.15, "alert": None},
    "reasoning_escalation_rate": {"warn": 0.10, "alert": None},
    "verification_pass_rate": {"warn": 0.90, "alert": None},  # warn below
    "hard_violation_count": {"warn": None, "alert": 0},  # any is actionable
}

# Metrics that breach when LOW rather than HIGH (e.g. "verification_pass_rate").
_BELOW_OK = {"verification_pass_rate"}

_METRIC_FIELDS = (
    "tool_calls",
    "tool_error_rate",
    "offload_rate",
    "verification_pass_rate",
    "reasoning_escalation_rate",
    "hard_violation_count",
)


def _bucket(ev: Mapping[str, Any]) -> tuple[str, str]:
    return (str(ev.get("backend") or "(unset)"), str(ev.get("profile") or "(unset)"))


def compute_metrics(events: Iterable[Mapping[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    """Aggregate metrics per (backend, profile) group.

    Metric derivation:
      - ``tool_error_rate``   = tool_results with ``is_error`` / tool_results
      - ``offload_rate``      = tool_results with ``offload_ref`` / tool_results
      - ``verification_pass_rate`` = ``verification_eval`` passed / total
      - ``reasoning_escalation_rate`` = block-criterion evals that failed /
        block-criterion evals (the event that triggers ``escalation_on_verification_failure``)
      - ``hard_violation_count`` = count of ``hard_violation`` events
    """
    stats: dict[tuple[str, str], dict[str, Any]] = defaultdict(lambda: {
        "tool_calls": 0, "tool_results": 0, "tool_errors": 0, "offloads": 0,
        "verification_evals": 0, "verification_passes": 0,
        "block_evals": 0, "block_failures": 0, "hard_violations": 0,
    })
    for ev in events:
        b = _bucket(ev)
        s = stats[b]
        etype = ev.get("type")
        if etype == "tool_call":
            s["tool_calls"] += 1
        elif etype == "tool_result":
            s["tool_results"] += 1
            if ev.get("is_error"):
                s["tool_errors"] += 1
            if ev.get("offload_ref"):
                s["offloads"] += 1
        elif etype == "verification_eval":
            s["verification_evals"] += 1
            if ev.get("passed"):
                s["verification_passes"] += 1
            if ev.get("verdict_on_failure") == "block":
                s["block_evals"] += 1
                if not ev.get("passed"):
                    s["block_failures"] += 1
        elif etype == "hard_violation":
            s["hard_violations"] += 1

    metrics: dict[tuple[str, str], dict[str, Any]] = {}
    for b, s in stats.items():
        results = s["tool_results"] or 1
        evals = s["verification_evals"] or 1
        blocks = s["block_evals"] or 1
        metrics[b] = {
            "backend": b[0],
            "profile": b[1],
            "tool_calls": s["tool_calls"],
            "tool_error_rate": round(s["tool_errors"] / results, 4),
            "offload_rate": round(s["offloads"] / results, 4),
            "verification_pass_rate": round(s["verification_passes"] / evals, 4),
            "reasoning_escalation_rate": round(s["block_failures"] / blocks, 4),
            "hard_violation_count": s["hard_violations"],
        }
    return metrics


def verify_schema(events: Iterable[Mapping[str, Any]]) -> list[str]:
    """Validate a canonical event log against the Canonical Event Log schema.

    Returns a list of human-readable schema-error strings (empty when valid).
    Advisory (report-only): a malformed log is surfaced, never fatal here.
    """
    from .events import validate_events

    return validate_events(events)


def export_snapshot(events: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Privacy-safe, metrics-only snapshot for SLI calibration sharing.

    The **only** thing safe to send back from a severed adopter repo to the
    framework for stable-SLI calibration (ADR-0037 #4). It contains ONLY
    aggregate rates/counts per ``(backend, profile)`` group - never tool
    outputs, never reasoning items, never verification-criterion text, never
    session IDs, never file paths. It includes the denominators (tool_results,
    verification_evals, block_evals) so a downstream aggregator can weight and
    derive distributions across many adopted runs.

    Returns ``{"schema_version": 1, "groups": [...]}`` where each group carries
    the aggregate counts and the provisional-metric rates.
    """
    stats: dict[tuple[str, str], dict[str, Any]] = defaultdict(lambda: {
        "events": 0, "tool_calls": 0, "tool_results": 0, "tool_errors": 0,
        "offloads": 0, "verification_evals": 0, "verification_passes": 0,
        "block_evals": 0, "block_failures": 0, "hard_violations": 0,
    })
    for ev in events:
        g = stats[_bucket(ev)]
        etype = ev.get("type")
        g["events"] += 1
        if etype == "tool_call":
            g["tool_calls"] += 1
        elif etype == "tool_result":
            g["tool_results"] += 1
            if ev.get("is_error"):
                g["tool_errors"] += 1
            if ev.get("offload_ref"):
                g["offloads"] += 1
        elif etype == "verification_eval":
            g["verification_evals"] += 1
            if ev.get("passed"):
                g["verification_passes"] += 1
            if ev.get("verdict_on_failure") == "block":
                g["block_evals"] += 1
                if not ev.get("passed"):
                    g["block_failures"] += 1
        elif etype == "hard_violation":
            g["hard_violations"] += 1

    groups = []
    for b in sorted(stats):
        s = stats[b]
        results, evals, blocks = s["tool_results"], s["verification_evals"], s["block_evals"]
        groups.append({
            "backend": b[0],
            "profile": b[1],
            "events": s["events"],
            "tool_calls": s["tool_calls"],
            "tool_results": s["tool_results"],
            "tool_errors": s["tool_errors"],
            "tool_error_rate": round(s["tool_errors"] / results, 4) if results else 0.0,
            "offloads": s["offloads"],
            "offload_rate": round(s["offloads"] / results, 4) if results else 0.0,
            "verification_evals": s["verification_evals"],
            "verification_passes": s["verification_passes"],
            "verification_pass_rate": round(s["verification_passes"] / evals, 4) if evals else 0.0,
            "block_evals": s["block_evals"],
            "block_failures": s["block_failures"],
            "reasoning_escalation_rate": round(s["block_failures"] / blocks, 4) if blocks else 0.0,
            "hard_violations": s["hard_violations"],
        })
    return {"schema_version": 1, "groups": groups}


def load_slis(path: str | Path) -> dict[tuple[str, str], dict[str, dict[str, Any]]]:
    """Load optional per-backend/per-profile SLI threshold overrides.

    Format (YAML), keyed by ``backend`` then ``profile``, each a partial
    ``{warn, alert}`` map per metric (a missing key falls back to the default in
    ``SLIS``)::

        overrides:
          openai_responses:
            openai-reasoning:
              tool_error_rate: { warn: 0.05, alert: 0.10 }
          deepseek:
            openai-medium:
              verification_pass_rate: { warn: 0.95 }

    Returns ``{(\"backend\", \"profile\"): {metric: {warn, alert}}}``. An absent,
    empty, or unparseable file yields ``{}`` - overrides are optional and the
    global defaults apply. Use after collecting real cross-backend data
    (ADR-0037 #4); promoted to a hard gate only once confident.
    """
    import yaml

    p = Path(path)
    if not p.exists():
        return {}
    try:
        data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}
    overrides = data.get("overrides", data) if isinstance(data, dict) else {}
    result: dict[tuple[str, str], dict[str, dict[str, Any]]] = {}
    for backend, profiles in (overrides or {}).items():
        if not isinstance(profiles, dict):
            continue
        for profile, metrics in profiles.items():
            if not isinstance(metrics, dict):
                continue
            result[(str(backend), str(profile))] = metrics
    return result


def _merge_slis(
    group_slis: Optional[Mapping[str, Mapping[str, Any]]], defaults: Mapping[str, Mapping[str, Any]]
) -> dict[str, dict[str, Any]]:
    """Merge a per-group override over the global defaults (partial override)."""
    merged: dict[str, dict[str, Any]] = {k: dict(v) for k, v in defaults.items()}
    for metric, th in (group_slis or {}).items():
        if isinstance(th, dict):
            merged.setdefault(metric, {}).update(th)
    return merged


def _format_rate(v: float) -> str:
    return f"{v * 100:.1f}%"


def report(
    metrics: Mapping[tuple[str, str], Mapping[str, Any]],
    *,
    slis: Optional[Mapping[str, Mapping[str, Any]]] = None,
    per_group: Optional[Mapping[tuple[str, str], Mapping[str, Mapping[str, Any]]]] = None,
) -> str:
    """Render a grouped, advisory report. Never fails (report-only).

    ``slis`` are the global default thresholds (``SLIS`` unless overridden);
    ``per_group`` maps a ``(backend, profile)`` group to *partial* threshold
    overrides (from ``load_slis``) that are merged over the defaults. This lets
    an operator calibrate SLIs per backend/profile once cross-backend data
    exists (ADR-0037 #4).
    """
    slis = slis or SLIS
    per_group = per_group or {}
    lines: list[str] = []
    if not metrics:
        return "==> Agent-Ops: no events to evaluate (report-only)\n"
    for b in sorted(metrics):
        m = metrics[b]
        eff = _merge_slis(per_group.get(b), slis)
        lines.append(f"==> Agent-Ops [{m['backend']} / {m['profile']}]")
        lines.append(f"  tool_calls:              {m['tool_calls']}")
        lines.append(f"  tool_error_rate:         {_format_rate(m['tool_error_rate'])}"
                     f"{_sli(m['tool_error_rate'], eff['tool_error_rate'], below_ok=False)}")
        lines.append(f"  offload_rate:            {_format_rate(m['offload_rate'])}"
                     f"{_sli(m['offload_rate'], eff['offload_rate'], below_ok=False)}")
        lines.append(f"  verification_pass_rate:  {_format_rate(m['verification_pass_rate'])}"
                     f"{_sli(m['verification_pass_rate'], eff['verification_pass_rate'], below_ok=True)}")
        lines.append(f"  reasoning_escalation:    {_format_rate(m['reasoning_escalation_rate'])}"
                     f"{_sli(m['reasoning_escalation_rate'], eff['reasoning_escalation_rate'], below_ok=False)}")
        lines.append(f"  hard_violation_count:    {m['hard_violation_count']}"
                     f"{_sli(m['hard_violation_count'], eff['hard_violation_count'], below_ok=False)}")
        lines.append("")
    lines.append("==> report-only (provisional SLIs; no gate enforced)")
    return "\n".join(lines) + "\n"


def _sli(value: Any, thresholds: Mapping[str, Any], *, below_ok: bool) -> str:
    """Return a ' [WARN]'/' [ALERT]' suffix, or '' if within limits."""
    warn = thresholds.get("warn")
    alert = thresholds.get("alert")
    # below_ok metrics (e.g. verification_pass_rate) exceed the threshold when LOW.
    def breaching(limit: Any) -> bool:
        if limit is None:
            return False
        if below_ok:
            return value < limit
        return value > limit

    if breaching(alert):
        return " [ALERT]"
    if breaching(warn):
        return " [WARN]"
    return ""
