"""SLI calibration helper (ADR-0037 #4).

Consumes the privacy-safe export snapshots (from ``check-agent-ops.sh --export``)
and computes, per ``(backend, profile)``, the pooled aggregate rates plus the
distribution across snapshots, then proposes ``warn``/``alert`` thresholds for an
``slis.yaml`` override.

The output is a PROPOSAL to be reviewed and committed on a branch off ``dev``
(open-source-style contribution) - it is not auto-applied. It never sees raw
event content: it only reads aggregate counts/rates from the snapshots.
"""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any, Iterable, Mapping, Optional

# Metrics that breach when HIGH (higher rate = worse).
_HIGH_BAD = {"tool_error_rate", "offload_rate", "reasoning_escalation_rate"}
# Metrics that breach when LOW (lower rate = worse).
_LOW_BAD = {"verification_pass_rate"}
# Metrics we never auto-propose (any occurrence is actionable); leave the
# framework default (alert > 0) in place.
_NO_PROPOSE = {"hard_violation_count"}

_COUNT_FIELDS = (
    "events", "tool_results", "tool_errors", "offloads", "verification_evals",
    "verification_passes", "block_evals", "block_failures", "hard_violations",
)

_RATE_FIELDS = ("tool_error_rate", "offload_rate", "verification_pass_rate", "reasoning_escalation_rate")


def aggregate(snapshots: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Pool privacy-safe export snapshots by ``(backend, profile)``.

    ``snapshots`` is an iterable of ``export_snapshot()`` dicts (each carrying a
    ``groups`` list). Returns one entry per ``(backend, profile)`` with the SUM
    of counters across all snapshots, the pooled rates, and the per-snapshot
    rates (for distribution).
    """
    acc: dict[tuple[str, str], dict[str, Any]] = {}
    for snap in snapshots:
        for g in snap.get("groups", []):
            key = (str(g["backend"]), str(g["profile"]))
            e = acc.get(key)
            if e is None:
                e = {
                    "backend": key[0],
                    "profile": key[1],
                    **{f: 0 for f in _COUNT_FIELDS},
                    "snap_rates": [],
                }
                acc[key] = e
            for f in _COUNT_FIELDS:
                e[f] += int(g.get(f, 0) or 0)
            e["snap_rates"].append({f: g.get(f) for f in _RATE_FIELDS})
    return list(acc.values())


def _rate(num: int, den: int) -> float:
    return round(num / den, 4) if den else 0.0


def pooled(entry: Mapping[str, Any]) -> dict[str, float]:
    """Pooled rates for one group (computed from summed counters)."""
    r = entry["tool_results"]
    v = entry["verification_evals"]
    b = entry["block_evals"]
    return {
        "tool_error_rate": _rate(entry["tool_errors"], r),
        "offload_rate": _rate(entry["offloads"], r),
        "verification_pass_rate": _rate(entry["verification_passes"], v),
        "reasoning_escalation_rate": _rate(entry["block_failures"], b),
    }


def _percentile(values: list[Optional[float]], p: float) -> Optional[float]:
    vals = sorted(v for v in values if v is not None)
    if not vals:
        return None
    k = (len(vals) - 1) * p
    lo, hi = math.floor(k), math.ceil(k)
    if lo == hi:
        return vals[lo]
    return vals[lo] + (vals[hi] - vals[lo]) * (k - lo)


def distribution(entry: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Per-snapshot distribution (min / p50 / p90 / max) for each rate field."""
    out: dict[str, dict[str, Any]] = {}
    for field in _RATE_FIELDS:
        vals = [r[field] for r in entry["snap_rates"]]
        out[field] = {
            "min": _percentile(vals, 0.0),
            "p50": _percentile(vals, 0.5),
            "p90": _percentile(vals, 0.9),
            "max": _percentile(vals, 1.0),
            "samples": len(vals),
        }
    return out


def propose_slis(
    entries: Iterable[Mapping[str, Any]],
    *,
    warn_scale: float = 1.2,
    alert_scale: float = 1.5,
    floor: float = 0.05,
) -> dict[tuple[str, str], dict[str, dict[str, float]]]:
    """Propose per-``(backend, profile)`` ``{warn, alert}`` thresholds.

    Rules (marked as a PROPOSAL to be reviewed, never auto-applied):
      - ``_HIGH_BAD`` metric: ``warn`` = pooled rate scaled up, ``alert`` further
        scaled; a small ``floor`` avoids a zero threshold on a clean profile.
      - ``_LOW_BAD`` metric (``verification_pass_rate``): ``warn``/``alert`` sit
        BELOW the observed pooled rate (a pass rate below ``warn`` is a breach).
      - ``_NO_PROPOSE`` metric: omitted so the caller inherits the default.

    Returns ``{(backend, profile): {metric: {"warn":..., "alert":...}}}``.
    """
    proposed: dict[tuple[str, str], dict[str, dict[str, float]]] = {}
    for entry in entries:
        key = (entry["backend"], entry["profile"])
        rates = pooled(entry)
        dist = distribution(entry)
        group: dict[str, dict[str, float]] = {}
        for field in _RATE_FIELDS:
            if field in _NO_PROPOSE:
                continue
            pooled_rate = rates[field]
            p90 = dist[field]["p90"]
            if field in _HIGH_BAD:
                base = max(pooled_rate, p90 or 0.0)
                warn = round(min(1.0, max(floor, base * warn_scale)), 4)
                # alert must sit clearly ABOVE warn for a high-bad metric.
                alert = round(min(1.0, max(warn * 1.25, base * alert_scale)), 4)
            else:  # _LOW_BAD - breach when LOW
                base = pooled_rate
                warn = round(min(1.0, max(0.0, base / warn_scale)), 4)
                # alert must sit clearly BELOW warn for a low-bad metric.
                alert = round(max(0.0, min(warn * 0.75, base / alert_scale)), 4)
            group[field] = {"warn": warn, "alert": alert}
        if group:
            proposed[key] = group
    return proposed


def render_slis(proposed: Mapping[tuple[str, str], Mapping[str, Mapping[str, Any]]]) -> str:
    """Render the proposal as an ``slis.yaml`` block (keyed by backend/profile)."""
    lines = ["# PROPOSED slis.yaml overrides - REVIEW before committing to a branch.",
             "# Aggregated from privacy-safe export snapshots (ADR-0037 #4)."]
    for (backend, profile) in sorted(proposed):
        lines.append(f"overrides:")
        lines.append(f"  {backend}:")
        lines.append(f"    {profile}:")
        metrics = proposed[(backend, profile)]
        for metric in sorted(metrics):
            th = metrics[metric]
            lines.append(f"      {metric}: {{ warn: {th['warn']}, alert: {th['alert']} }}")
    return "\n".join(lines) + "\n"
