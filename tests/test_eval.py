"""Agent-Ops eval tests (ADR-0037 Decision B).

Covers metric derivation from the canonical event log, backend/profile grouping
for cross-backend A/B, and the provisional report-only SLI behavior.
"""

import unittest
from pathlib import Path

from _path import REPO_ROOT  # noqa: F401

from runtime.eval import SLIS, compute_metrics, report
from runtime.events import EventLog


def _fixture_events(fail_block_verification: bool = False):
    """Build a small event log recording a healthy backend plus one metric."""

    import json
    import tempfile

    td = tempfile.TemporaryDirectory()
    try:
        log = EventLog(Path(td.name) / "events.jsonl", backend="openai_responses", profile="openai-reasoning")
        log.user_intent("test task", session_id="s1")
        log.assistant_reasoning({"opaque": "r"}, session_id="s1")
        log.tool_call("bash", {"command": "ls"}, "c1", session_id="s1")
        log.tool_result("c1", "file1", session_id="s1", is_error=False)
        log.tool_call("read", {"path": "x"}, "c2", session_id="s1")
        log.tool_result("c2", "out", session_id="s1", is_error=True)
        log.verification_eval("output matches spec", True, verdict_on_failure="block", session_id="s1")
        if fail_block_verification:
            log.verification_eval("no secrets leak", False, verdict_on_failure="block", session_id="s1")
        log.hard_violation("permission gate: denied", session_id="s1")
        lines = log.path.read_text(encoding="utf-8").strip().splitlines()
        return [json.loads(line) for line in lines]
    finally:
        td.cleanup()


class EvalTests(unittest.TestCase):
    def test_compute_metrics_groups_by_backend_profile(self):
        events = _fixture_events()
        metrics = compute_metrics(events)
        self.assertEqual(len(metrics), 1)
        (backend, profile), m = next(iter(metrics.items()))
        self.assertEqual(backend, "openai_responses")
        self.assertEqual(profile, "openai-reasoning")

    def test_tool_error_rate(self):
        metrics = compute_metrics(_fixture_events())
        m = next(iter(metrics.values()))
        # 1 error out of 2 tool results -> 0.5
        self.assertAlmostEqual(m["tool_error_rate"], 0.5)

    def test_verification_pass_rate(self):
        metrics = compute_metrics(_fixture_events())
        m = next(iter(metrics.values()))
        # 1 passed of 1 eval -> 1.0
        self.assertAlmostEqual(m["verification_pass_rate"], 1.0)

    def test_reasoning_escalation_rate_when_block_fails(self):
        metrics = compute_metrics(_fixture_events(fail_block_verification=True))
        m = next(iter(metrics.values()))
        # 1 block-criterion failed of 2 block evals -> 0.5
        self.assertAlmostEqual(m["reasoning_escalation_rate"], 0.5)

    def test_hard_violation_count(self):
        metrics = compute_metrics(_fixture_events())
        m = next(iter(metrics.values()))
        self.assertEqual(m["hard_violation_count"], 1)

    def test_offload_rate(self):
        import json
        import tempfile
        from pathlib import Path

        td = tempfile.TemporaryDirectory()
        try:
            log = EventLog(Path(td.name) / "e.jsonl", backend="deepseek", profile="openai-medium")
            log.tool_result("c1", "out", session_id="s", offload_ref="offload/x.json")
            log.tool_result("c2", "out", session_id="s")
            events = [json.loads(l) for l in log.path.read_text().strip().splitlines()]
            m = next(iter(compute_metrics(events).values()))
            self.assertAlmostEqual(m["offload_rate"], 0.5)
        finally:
            td.cleanup()

    def test_report_is_advisory_and_never_fails(self):
        from runtime.eval import report

        metrics = compute_metrics(_fixture_events(fail_block_verification=True))
        text = report(metrics)
        # advisory footer present, no exception raised
        self.assertIn("report-only", text)
        # The backend/profile group name should appear in the report
        self.assertIn("openai_responses", text)

    def test_verify_schema_reports_malformed_log(self):
        from runtime.eval import verify_schema

        # A well-formed fixture log validates clean.
        self.assertEqual(verify_schema(_fixture_events()), [])
        # A malformed event (extra unknown property, since additionalProperties=false)
        # is surfaced as a schema error, not silently dropped.
        bad = {"seq": 999, "type": "tool_result", "at": "2026-11-30T00:00:00Z", "bogus": True}
        errors = verify_schema([bad])
        self.assertTrue(any("bogus" in e for e in errors))

    def test_sli_marks_alert_on_high_error_rate(self):
        from runtime.eval import _sli

        # tool_error_rate is a "high" metric (below_ok=False): value > alert -> ALERT
        suffix = _sli(0.25, SLIS["tool_error_rate"], below_ok=False)
        self.assertEqual(suffix, " [ALERT]")
        suffix = _sli(0.05, SLIS["tool_error_rate"], below_ok=False)
        self.assertEqual(suffix, "")

    def test_sli_warns_below_verification_pass(self):
        from runtime.eval import _sli

        # verification_pass_rate is below_ok=True: low value is a breach
        suffix = _sli(0.80, SLIS["verification_pass_rate"], below_ok=True)
        self.assertEqual(suffix, " [WARN]")
        suffix = _sli(0.95, SLIS["verification_pass_rate"], below_ok=True)
        self.assertEqual(suffix, "")


if __name__ == "__main__":
    unittest.main()
