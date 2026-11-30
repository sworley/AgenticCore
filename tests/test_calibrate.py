"""SLI calibration tests (ADR-0037 #4).

Covers grouping/pooling of privacy-safe export snapshots, direction-aware
proposed threshold ordering, and the renderer.
"""

import unittest

from _path import REPO_ROOT  # noqa: F401

from runtime.calibrate import aggregate, distribution, pooled, propose_slis, render_slis


def _snap(events=8, errors=2, evals=4, passes=3, block_fail=1, offloads=1, hards=0,
          backend="openai_responses", profile="openai-reasoning"):
    """A single export-snapshot group dict (mimics export_snapshot output)."""
    return {
        "schema_version": 1,
        "groups": [{
            "backend": backend, "profile": profile,
            "events": events,
            "tool_calls": events,
            "tool_results": events,
            "tool_errors": errors,
            "tool_error_rate": round(errors / events, 4) if events else 0.0,
            "offloads": offloads,
            "offload_rate": round(offloads / events, 4) if events else 0.0,
            "verification_evals": evals,
            "verification_passes": passes,
            "verification_pass_rate": round(passes / evals, 4) if evals else 0.0,
            "block_evals": evals,
            "block_failures": block_fail,
            "reasoning_escalation_rate": round(block_fail / evals, 4) if evals else 0.0,
            "hard_violations": hards,
        }],
    }


class CalibrateTests(unittest.TestCase):
    def test_aggregate_pools_counts_across_snapshots(self):
        snaps = [_snap(errors=1, evals=2, passes=1), _snap(errors=3, evals=4, passes=4)]
        entries = aggregate(snaps)
        self.assertEqual(len(entries), 1)
        e = entries[0]
        self.assertEqual(e["tool_errors"], 4)
        self.assertEqual(e["tool_results"], 16)
        self.assertEqual(e["verification_evals"], 6)
        self.assertEqual(e["verification_passes"], 5)
        # Pooled rate recomputed from summed counters.
        self.assertAlmostEqual(pooled(e)["tool_error_rate"], round(4 / 16, 4))

    def test_pooled_and_distribution(self):
        entries = aggregate([_snap(errors=1), _snap(errors=3)])
        e = entries[0]
        rates = pooled(e)
        self.assertAlmostEqual(rates["tool_error_rate"], 0.25)
        dist = distribution(e)
        self.assertEqual(dist["tool_error_rate"]["samples"], 2)  # two snapshots
        self.assertAlmostEqual(dist["tool_error_rate"]["min"], 0.125)  # 1/8

    def test_proposed_high_bad_ordering(self):
        # tool_error_rate breaches HIGH: warn must be < alert.
        proposed = propose_slis(aggregate([_snap(errors=2)]))
        th = proposed[("openai_responses", "openai-reasoning")]["tool_error_rate"]
        self.assertLess(th["warn"], th["alert"])
        self.assertGreater(th["alert"], 0)

    def test_proposed_low_bad_ordering(self):
        # verification_pass_rate breaches LOW: warn must be > alert.
        proposed = propose_slis(aggregate([_snap(evals=4, passes=3)]))
        th = proposed[("openai_responses", "openai-reasoning")]["verification_pass_rate"]
        self.assertGreater(th["warn"], th["alert"])

    def test_render_slis_emits_yaml_block(self):
        proposed = propose_slis(aggregate([_snap()]))
        text = render_slis(proposed)
        self.assertIn("overrides:", text)
        self.assertIn("openai_responses:", text)
        self.assertIn("openai-reasoning:", text)
        self.assertIn("tool_error_rate:", text)
        self.assertIn("PROPOSED", text)


if __name__ == "__main__":
    unittest.main()
