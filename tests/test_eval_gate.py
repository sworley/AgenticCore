"""Deterministic fixture-log gate (ADR-0037 Decision B).

Regression gate over a COMMITTED, deterministic canonical event log. It asserts
the metrics aggregator + schema validity + report markers are stable for a fixed
input, so a drift in the wire/schema/metrics logic fails here (fail-closed) -
this is the deterministic CI gate, NOT a live-metrics SLO check (which remains
report-only until thresholds are stable).
"""

import json
import unittest

from _path import REPO_ROOT  # noqa: F401

from runtime.eval import SLIS, compute_metrics, report, verify_schema

FIXTURES = REPO_ROOT / "tests" / "fixtures" / "agent-ops"
FIXTURE_LOG = FIXTURES / "golden-events.jsonl"
GOLDEN_METRICS = FIXTURES / "golden-metrics.json"


def _load_fixture():
    events = []
    with FIXTURE_LOG.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                events.append(json.loads(line))
    return events


class FixtureGateTests(unittest.TestCase):
    def test_fixture_is_schema_valid(self):
        errors = verify_schema(_load_fixture())
        self.assertEqual(errors, [])

    def test_metrics_match_golden_snapshot(self):
        events = _load_fixture()
        metrics = compute_metrics(events)
        golden = json.loads(GOLDEN_METRICS.read_text(encoding="utf-8"))
        # Exactly one (backend, profile) group in the fixture.
        self.assertEqual(len(metrics), 1)
        (backend, profile), m = next(iter(metrics.items()))
        key = f"{backend}/{profile}"
        self.assertIn(key, golden)
        expected = golden[key]
        for name, value in expected.items():
            with self.subTest(metric=name):
                self.assertEqual(m[name], value, f"metric {name} drifted from golden")
        # The computed metrics dict must carry the exact resolved fields.
        self.assertEqual(set(m.keys()), set(expected.keys()))

    def test_report_markers_are_stable(self):
        metrics = compute_metrics(_load_fixture())
        text = report(metrics)
        # Threshold expectations from the fixture (global provisional SLIS):
        #   tool_error_rate 0.25 > alert 0.20 -> ALERT
        self.assertIn("[ALERT]", text)
        #   offload_rate 0.25 > warn 0.15 -> WARN
        self.assertIn("[WARN]", text)
        #   reasoning_escalation 0.5 > warn 0.10 -> WARN
        self.assertIn("[WARN]", text)
        #   hard_violation_count 1 > alert 0 -> ALERT
        self.assertIn("[ALERT]", text)
        # The report is advisory.
        self.assertIn("report-only", text)

    def test_report_respects_per_group_override_for_fixture(self):
        metrics = compute_metrics(_load_fixture())
        group = ("openai_responses", "openai-reasoning")
        # Override the alert-triggering tool_error_rate above its default alert
        # so it no longer breaches -> no [ALERT] from tool_error_rate.
        per = {group: {"tool_error_rate": {"warn": 0.30, "alert": 0.60}}}
        text = report(metrics, per_group=per)
        # hard_violation still alerts (any is actionable) regardless of override.
        self.assertIn("[ALERT]", text)
        # tool_error_rate 0.25 is now under warn 0.30, so the report no longer
        # flags it specifically.
        tool_error_line = next(l for l in text.splitlines() if l.strip().startswith("tool_error_rate:"))
        self.assertNotIn("[WARN]", tool_error_line)
        self.assertNotIn("[ALERT]", tool_error_line)


if __name__ == "__main__":
    unittest.main()
