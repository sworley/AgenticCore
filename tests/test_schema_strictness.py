"""Hard-constraint test: every tool schema emitted under strict_json mode must
pass programmatic validation - additionalProperties:false present, and EVERY
declared property present in `required`."""

import unittest

# Ensure repo root importable.
from _path import REPO_ROOT  # noqa: F401

from runtime.profile import ModelProfile, ReasoningControl
from runtime.prompt_renderer import render_schema_tools


def strict_profile() -> ModelProfile:
    return ModelProfile(
        name="openai-medium",
        wire_protocol="openai_chat",
        markup_renderer="markdown",
        scaffolding_style="declarative",
        tool_schema_mode="strict_json",
        reasoning_control=ReasoningControl(kind="effort", default="medium"),
        history_policy="preserve_opaque_items",
    )


def flexible_profile() -> ModelProfile:
    return ModelProfile(
        name="bedrock-claude",
        wire_protocol="bedrock_converse",
        markup_renderer="xml",
        scaffolding_style="procedural",
        tool_schema_mode="flexible",
        reasoning_control=ReasoningControl(kind="thinking_budget", budget_map={"low": 1, "medium": 2, "high": 3}),
        history_policy="compact_and_rewrite",
    )


SAMPLE_TOOLS = [
    {
        "name": "bash",
        "description": "Run a shell command",
        "parameters": {
            "type": "object",
            "properties": {
                "command": {"type": "string"},
                "timeout": {"type": "integer"},
            },
        },
    },
    {
        "name": "write_file",
        "description": "Write a file",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "content": {"type": "string"},
            },
            "required": ["path"],  # deliberately incomplete - must be completed
        },
    },
]


class SchemaStrictnessTests(unittest.TestCase):
    def test_strict_mode_sets_additional_properties_false(self):
        for tool in render_schema_tools(SAMPLE_TOOLS, strict_profile()):
            params = tool["parameters"]
            self.assertTrue(params["additionalProperties"] is False,
                            f"additionalProperties must be false for {tool['name']}")

    def test_strict_mode_required_covers_every_property(self):
        for tool in render_schema_tools(SAMPLE_TOOLS, strict_profile()):
            params = tool["parameters"]
            required = set(params["required"])
            props = set(params["properties"].keys())
            missing = props - required
            self.assertEqual(missing, set(),
                             f"{tool['name']} missing required entries for: {missing}")

    def test_strict_mode_completes_partial_required(self):
        tools = render_schema_tools(SAMPLE_TOOLS, strict_profile())
        write_tool = next(t for t in tools if t["name"] == "write_file")
        self.assertIn("path", write_tool["parameters"]["required"])
        self.assertIn("content", write_tool["parameters"]["required"])

    def test_flexible_mode_leaves_tools_untouched(self):
        tools = render_schema_tools(SAMPLE_TOOLS, flexible_profile())
        self.assertEqual(tools, SAMPLE_TOOLS)
        # flexible mode must NOT inject additionalProperties / complete required
        self.assertNotIn("additionalProperties", tools[0]["parameters"])


if __name__ == "__main__":
    unittest.main()
