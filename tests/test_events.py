"""Canonical Event Log tests: backend/profile tagging for cross-backend A/B,
schema validity, and scratchpad offload."""

import json
import tempfile
import unittest
from pathlib import Path

from _path import REPO_ROOT  # noqa: F401

from runtime.events import EventLog, offload_oversized, read_events, validate_events


class EventLogTests(unittest.TestCase):
    def test_backend_and_profile_are_tagged_on_every_event(self):
        with tempfile.TemporaryDirectory() as td:
            log = EventLog(Path(td) / "events.jsonl", backend="openai_chat", profile="openai-medium")
            log.user_intent("do the thing", session_id="ses-1")
            log.tool_call("bash", {"command": "ls"}, "call_1", session_id="ses-1")
            log.tool_result("call_1", "file1", session_id="ses-1")
            events = read_events(log.path)
            self.assertEqual(len(events), 3)
            for ev in events:
                self.assertEqual(ev["backend"], "openai_chat")
                self.assertEqual(ev["profile"], "openai-medium")

    def test_per_event_backend_override_wins(self):
        with tempfile.TemporaryDirectory() as td:
            log = EventLog(Path(td) / "events.jsonl", backend="openai_chat", profile="openai-medium")
            log.append("assistant_message", session_id="s", content="hi", backend="openai_responses")
            events = read_events(log.path)
            self.assertEqual(events[0]["backend"], "openai_responses")

    def test_events_are_schema_valid(self):
        with tempfile.TemporaryDirectory() as td:
            log = EventLog(Path(td) / "events.jsonl", backend="deepseek", profile="openai-medium")
            log.user_intent("task", session_id="s")
            log.assistant_reasoning({"opaque": "r"}, session_id="s")
            log.tool_call("read", {"path": "x"}, "c1", session_id="s")
            log.tool_result("c1", "out", session_id="s")
            log.assistant_message("done", session_id="s")
            events = read_events(log.path)
            self.assertEqual(validate_events(events), [])

    def test_offload_oversized_spills_to_scratch(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            payload = "x" * 50_000
            ref = offload_oversized(base, payload, threshold=10_000)
            self.assertIsNotNone(ref)
            self.assertTrue(ref.startswith("offload/"))
            offload_file = base / ref
            self.assertTrue(offload_file.exists())
            self.assertEqual(json.loads(offload_file.read_text())["bytes"], len(payload))

    def test_small_payload_not_offloaded(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertIsNone(offload_oversized(Path(td), "small", threshold=10_000))


if __name__ == "__main__":
    unittest.main()
