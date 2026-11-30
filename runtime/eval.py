"""Agent-Ops evaluation surface (ADR-0037 Decision B).

Derives reliability metrics from the canonical event log, grouped by
``backend``/``profile`` so cross-backend A/B (e.g. DeepSeek on Chat Completions vs
ChatGPT on the Responses API) is a clean comparison.

Report-only by default: ``report()`` applies the *provisional* warn/alert SLIs but
never fails - it is advisory until the thresholds are promoted to a hard gate.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Iterable, Mapping, Optional

# Provisional SLIs (ADR-0037 #4): warn/alert thresholds. Marked provisional and
# to be recalibrated after the first real data and/or per backend/profile.
SLIS = {
    "tool_error_rate": {"warn": 0.10, "alert": 0.20},
    "offload_rate": {"warn": 0.15, "alert": None},
    "reasoning_escalation_rate": {"warn": 0.10, "alert": None},
    "verification_pass_rate": {"warn": 0.90, "alert": None},  # warn below
    "hard_violation_count": {"warn": None, "alert": 0},  # any is actionable
}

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


def _format_rate(v: float) -> str:
    return f"{v * 100:.1f}%"


def report(metrics: Mapping[tuple[str, str], Mapping[str, Any]], *, slis: Optional[Mapping[str, Mapping[str, Any]]] = None) -> str:
    """Render a grouped, advisory report. Never fails (report-only)."""
    slis = slis or SLIS
    lines: list[str] = []
    if not metrics:
        return "==> Agent-Ops: no events to evaluate (report-only)\n"
    for b in sorted(metrics):
        m = metrics[b]
        lines.append(f"==> Agent-Ops [{m['backend']} / {m['profile']}]")
        lines.append(f"  tool_calls:              {m['tool_calls']}")
        lines.append(f"  tool_error_rate:         {_format_rate(m['tool_error_rate'])}"
                     f"{_sli(m['tool_error_rate'], slis['tool_error_rate'], below_ok=False)}")
        lines.append(f"  offload_rate:            {_format_rate(m['offload_rate'])}"
                     f"{_sli(m['offload_rate'], slis['offload_rate'], below_ok=False)}")
        lines.append(f"  verification_pass_rate:  {_format_rate(m['verification_pass_rate'])}"
                     f"{_sli(m['verification_pass_rate'], slis['verification_pass_rate'], below_ok=True)}")
        lines.append(f"  reasoning_escalation:    {_format_rate(m['reasoning_escalation_rate'])}"
                     f"{_sli(m['reasoning_escalation_rate'], slis['reasoning_escalation_rate'], below_ok=False)}")
        lines.append(f"  hard_violation_count:    {m['hard_violation_count']}"
                     f"{_sli(m['hard_violation_count'], slis['hard_violation_count'], below_ok=False)}")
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
