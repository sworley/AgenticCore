"""Wire adapter tests.

Covers:
  - multi-turn tool-call state preservation
  - opaque reasoning preservation (never dropped/rewritten) across OpenAI histories
  - function_call/function_call_output and toolUse/toolResult round-trips
  - identical task execution across profiles using mocked provider payloads
"""

import unittest

from _path import REPO_ROOT  # noqa: F401

from runtime import adapters  # noqa: F401  (register adapters)
from runtime.events import make_event
from runtime.profile import load_profiles
from runtime.wire import adapt, get_adapter, register_adapter


def canonical_multi_turn():
    """A 3-turn tool-call sequence with interleaved opaque reasoning."""
    return [
        make_event("user_intent", seq=0, role="user", content="List files in cwd"),
        make_event("assistant_reasoning", seq=1, role="assistant", reasoning={"opaque": "encrypted-reason-A"}),
        make_event("tool_call", seq=2, tool_name="bash", arguments={"command": "ls"}, tool_call_id="call_1"),
        make_event("tool_result", seq=3, tool_call_id="call_1", output="file1\nfile2"),
        make_event("assistant_reasoning", seq=4, role="assistant", reasoning={"opaque": "encrypted-reason-B"}),
        make_event("tool_call", seq=5, tool_name="read", arguments={"path": "file1"}, tool_call_id="call_2"),
        make_event("tool_result", seq=6, tool_call_id="call_2", output="contents of file1"),
        make_event("assistant_message", seq=7, role="assistant", content="Done"),
    ]


TOOLS = [
    {"name": "bash", "description": "run a command", "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}},
    {"name": "read", "description": "read a file", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}},
]


def profiles():
    return load_profiles(REPO_ROOT / "profiles.yaml")


class OpenAIChatPreservationTests(unittest.TestCase):
    def test_reasoning_preserved_verbatim(self):
        req = adapt("openai_chat", canonical_multi_turn(), tools=TOOLS, profile=profiles().profiles["openai-medium"], model="m")
        msgs = req["messages"]
        # Reasoning A and B must be present (never dropped/rewritten).
        reasoning_texts = [m.get("reasoning_content") for m in msgs if "reasoning_content" in m]
        self.assertTrue(any("encrypted-reason-A" in str(r) for r in reasoning_texts), "reasoning A dropped")
        self.assertTrue(any("encrypted-reason-B" in str(r) for r in reasoning_texts), "reasoning B dropped")

    def test_tool_call_and_result_pairing(self):
        req = adapt("openai_chat", canonical_multi_turn(), tools=TOOLS, profile=profiles().profiles["openai-medium"], model="m")
        msgs = req["messages"]
        tool_msgs = [m for m in msgs if m.get("role") == "tool"]
        self.assertEqual(tool_msgs[0]["tool_call_id"], "call_1")
        self.assertEqual(tool_msgs[1]["tool_call_id"], "call_2")
        assistant_toolcalls = [m for m in msgs if m.get("tool_calls")]
        calls = [tc for m in assistant_toolcalls for tc in m["tool_calls"]]
        self.assertEqual([c["id"] for c in calls], ["call_1", "call_2"])

    def test_final_assistant_message_present(self):
        req = adapt("openai_chat", canonical_multi_turn(), tools=TOOLS, profile=profiles().profiles["openai-medium"], model="m")
        self.assertIn("Done", [m.get("content") for m in req["messages"]])


class OpenAIResponsesPreservationTests(unittest.TestCase):
    def test_reasoning_items_preserved_verbatim(self):
        req = adapt("openai_responses", canonical_multi_turn(), tools=TOOLS, profile=profiles().profiles["openai-reasoning"], model="m")
        items = req["input"]
        reasoning_items = [it for it in items if it.get("type") == "reasoning"]
        self.assertGreaterEqual(len(reasoning_items), 2)
        self.assertTrue(any("encrypted-reason-A" in json_str(it) for it in reasoning_items))
        self.assertTrue(any("encrypted-reason-B" in json_str(it) for it in reasoning_items))

    def test_function_call_output_pairing(self):
        req = adapt("openai_responses", canonical_multi_turn(), tools=TOOLS, profile=profiles().profiles["openai-reasoning"], model="m")
        items = req["input"]
        calls = [it for it in items if it.get("type") == "function_call"]
        outputs = [it for it in items if it.get("type") == "function_call_output"]
        self.assertEqual([c["call_id"] for c in calls], ["call_1", "call_2"])
        self.assertEqual([o["call_id"] for o in outputs], ["call_1", "call_2"])

    def test_strict_tools_emitted(self):
        req = adapt("openai_responses", canonical_multi_turn(), tools=TOOLS, profile=profiles().profiles["openai-reasoning"], model="m")
        self.assertTrue(all(t.get("strict") is True for t in req["tools"]))
        self.assertTrue(all(t["parameters"].get("additionalProperties") is False for t in req["tools"]))


class BedrockAndAnthropicTests(unittest.TestCase):
    def test_bedrock_tool_use_result_roundtrip(self):
        req = adapt("bedrock_converse", canonical_multi_turn(), tools=TOOLS, profile=profiles().profiles["bedrock-claude"], model="m")
        msgs = req["messages"]
        tool_use_ids = [blk["toolUse"]["toolUseId"] for m in msgs if m["role"] == "assistant" for blk in m["content"] if "toolUse" in blk]
        tool_result_ids = [blk["toolResult"]["toolUseId"] for m in msgs if m["role"] == "user" for blk in m["content"] if "toolResult" in blk]
        self.assertEqual(tool_use_ids, ["call_1", "call_2"])
        self.assertEqual(tool_result_ids, ["call_1", "call_2"])

    def test_anthropic_tool_use_result_roundtrip(self):
        req = adapt("anthropic_messages", canonical_multi_turn(), tools=TOOLS, profile=profiles().profiles["bedrock-claude"], model="m")
        msgs = req["messages"]
        use_ids = [blk["id"] for m in msgs if m["role"] == "assistant" for blk in m["content"] if blk.get("type") == "tool_use"]
        result_ids = [blk["tool_use_id"] for m in msgs if m["role"] == "user" for blk in m["content"] if blk.get("type") == "tool_result"]
        self.assertEqual(use_ids, ["call_1", "call_2"])
        self.assertEqual(result_ids, ["call_1", "call_2"])


class CrossProfileEquivalenceTests(unittest.TestCase):
    def test_same_canonical_events_yield_equivalent_semantics(self):
        """openai-medium (chat) and openai-reasoning (responses) both carry the
        same tool calls, outputs, and reasoning from the same event log."""
        ev = canonical_multi_turn()
        chat = adapt("openai_chat", ev, tools=TOOLS, profile=profiles().profiles["openai-medium"], model="m")
        resp = adapt("openai_responses", ev, tools=TOOLS, profile=profiles().profiles["openai-reasoning"], model="m")

        # Both must include the tool names.
        chat_tool_names = [tc["function"]["name"] for m in chat["messages"] if m.get("tool_calls") for tc in m["tool_calls"]]
        resp_tool_names = [it["name"] for it in resp["input"] if it.get("type") == "function_call"]
        self.assertEqual(chat_tool_names, ["bash", "read"])
        self.assertEqual(resp_tool_names, ["bash", "read"])

        # Both must preserve reasoning.
        chat_reasoning = " ".join(str(m.get("reasoning_content", "")) for m in chat["messages"])
        resp_reasoning = " ".join(str(it) for it in resp["input"] if it.get("type") == "reasoning")
        self.assertIn("encrypted-reason-A", chat_reasoning)
        self.assertIn("encrypted-reason-A", resp_reasoning)


def json_str(obj):
    import json
    return json.dumps(obj, default=str)


if __name__ == "__main__":
    unittest.main()
