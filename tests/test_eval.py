"""Agent-Ops eval tests (ADR-0037 Decision B).

Covers metric derivation from the canonical event log, backend/profile grouping
for cross-backend A/B, and the provisional report-only SLI behavior.
"""

import unittest
from pathlib import Path

from _path import REPO_ROOT  # noqa: F401

from runtime.eval import SLIS, compute_metrics, export_snapshot, load_slis, report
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


class SliOverrideTests(unittest.TestCase):
    def _write(self, text: str) -> Path:
        import tempfile
        p = Path(tempfile.mkdtemp()) / "slis.yaml"
        p.write_text(text, encoding="utf-8")
        return p

    def test_load_slis_parses_nested_overrides(self):
        import tempfile
        p = Path(tempfile.mkdtemp()) / "slis.yaml"
        p.write_text(
            "overrides:\n"
            "  openai_responses:\n"
            "    openai-reasoning:\n"
            "      tool_error_rate: { warn: 0.05, alert: 0.10 }\n"
            "  deepseek:\n"
            "    openai-medium:\n"
            "      verification_pass_rate: { warn: 0.95 }\n",
            encoding="utf-8",
        )
        over = load_slis(p)
        self.assertIn(("openai_responses", "openai-reasoning"), over)
        self.assertEqual(over[("openai_responses", "openai-reasoning")]["tool_error_rate"], {"warn": 0.05, "alert": 0.10})
        self.assertEqual(over[("deepseek", "openai-medium")]["verification_pass_rate"], {"warn": 0.95})

    def test_load_slis_absent_file_returns_empty(self):
        self.assertEqual(load_slis(Path("/nonexistent/does-not-exist.yaml")), {})

    def test_report_uses_override_when_present(self):
        import json
        import tempfile

        # Build a group whose offload_rate is 0.50 (1 of 2 tool results).
        td = tempfile.TemporaryDirectory()
        try:
            log = EventLog(Path(td.name) / "e.jsonl", backend="openai_responses", profile="openai-reasoning")
            log.tool_result("c1", "out", session_id="s", offload_ref="offload/x.json")
            log.tool_result("c2", "out", session_id="s")
            events = [json.loads(l) for l in log.path.read_text().strip().splitlines()]
            metrics = compute_metrics(events)
            group = ("openai_responses", "openai-reasoning")

            def offload_line(text: str) -> str:
                return next(l for l in text.splitlines() if l.strip().startswith("offload_rate:"))

            # Default: warn > 0.15, so 0.50 -> offload_rate flags [WARN].
            self.assertIn("[WARN]", offload_line(report(metrics)))
            # Override raises warn to 0.60 -> 0.50 no longer breaches offload.
            per = {group: {"offload_rate": {"warn": 0.60, "alert": None}}}
            text = report(metrics, per_group=per)
            self.assertNotIn("[WARN]", offload_line(text))
            self.assertNotIn("[ALERT]", offload_line(text))
        finally:
            td.cleanup()

    def test_merge_slis_partial_override_keeps_defaults(self):
        from runtime.eval import _merge_slis

        merged = _merge_slis({"tool_error_rate": {"warn": 0.05}}, SLIS)
        # The overridden metric uses the override...
        self.assertEqual(merged["tool_error_rate"]["warn"], 0.05)
        # ...the alert is inherited from the global default.
        self.assertEqual(merged["tool_error_rate"]["alert"], 0.20)
        # Unrelated metrics keep their defaults.
        self.assertEqual(merged["offload_rate"], {"warn": 0.15, "alert": None})


class ExportSnapshotTests(unittest.TestCase):
    def test_snapshot_has_expected_counts_and_rates(self):
        import json
        snap = export_snapshot(_fixture_events())
        self.assertEqual(snap["schema_version"], 1)
        self.assertEqual(len(snap["groups"]), 1)
        g = snap["groups"][0]
        self.assertEqual(g["backend"], "openai_responses")
        self.assertEqual(g["profile"], "openai-reasoning")
        # 2 tool_calls in the fixture (c1, c2), 1 error.
        self.assertEqual(g["tool_calls"], 2)
        self.assertEqual(g["tool_results"], 2)
        self.assertEqual(g["tool_errors"], 1)
        self.assertAlmostEqual(g["tool_error_rate"], 0.5)
        # 1 verification eval, 1 pass -> 1.0
        self.assertEqual(g["verification_evals"], 1)
        self.assertEqual(g["verification_passes"], 1)
        self.assertAlmostEqual(g["verification_pass_rate"], 1.0)
        # 1 hard violation.
        self.assertEqual(g["hard_violations"], 1)
        # A no-content snapshot is JSON-serializable.
        json.dumps(snap)

    def test_snapshot_never_leaks_content(self):
        import json
        import tempfile

        # Build a log with distinctive content-bearing fields (tool output,
        # reasoning, verification criterion, session id, file path).
        td = tempfile.TemporaryDirectory()
        try:
            log = EventLog(Path(td.name) / "e.jsonl", backend="openai_responses", profile="openai-reasoning")
            log.user_intent("proprietary-user-intent-content", session_id="ses-CORP-98765")
            log.assistant_reasoning({"opaque": "SECRET-REASONING-BLOB"}, session_id="ses-CORP-98765")
            log.tool_call("bash", {"command": "proprietary-command"}, "c1", session_id="ses-CORP-98765")
            log.tool_result("c1", "PROPRIETARY-TOOL-OUTPUT-private-key=xxxx", session_id="ses-CORP-98765")
            log.verification_eval("proprietary-criterion", False, verdict_on_failure="block", session_id="ses-CORP-98765")
            log.hard_violation("secret-scan: found AKIA...", session_id="ses-CORP-98765")
            events = [json.loads(l) for l in log.path.read_text().strip().splitlines()]
            snap = export_snapshot(events)
            blob = json.dumps(snap)
            for needle in ("proprietary", "SECRET-REASONING-BLOB", "PROPRIETARY-TOOL-OUTPUT",
                           "private-key=xxxx", "proprietary-criterion", "AKIA", "ses-CORP"):
                self.assertNotIn(needle, blob, f"snapshot leaked content: {needle}")
        finally:
            td.cleanup()

    def test_offload_denominator_reported(self):
        import json
        import tempfile

        td = tempfile.TemporaryDirectory()
        try:
            log = EventLog(Path(td.name) / "e.jsonl", backend="deepseek", profile="openai-medium")
            log.tool_result("c1", "out", session_id="s", offload_ref="offload/x.json")
            log.tool_result("c2", "out", session_id="s")
            events = [json.loads(l) for l in log.path.read_text().strip().splitlines()]
            g = export_snapshot(events)["groups"][0]
            self.assertEqual(g["offloads"], 1)
            self.assertEqual(g["tool_results"], 2)
            self.assertAlmostEqual(g["offload_rate"], 0.5)
        finally:
            td.cleanup()


if __name__ == "__main__":
    unittest.main()
