"""Prompt renderer tests: markdown/declarative vs xml/procedural diffs,
and IR schema validation."""

import unittest

from _path import REPO_ROOT  # noqa: F401

from runtime.profile import ModelProfile, ReasoningControl
from runtime.prompt_ir import PromptIR, VerificationCriterion, from_dict
from runtime.prompt_renderer import render_prompt


def make_ir() -> PromptIR:
    return PromptIR(
        role="lead-engineer",
        role_goal="Orchestrate the project.",
        maturity_level="L3",
        scope="program",
        hard_constraints=["Never merge without HIL LGTM.", "Never tear down .00."],
        workspace_context=[".01 is the management repo."],
        verification_criteria=[
            VerificationCriterion(criterion="All gates honored.", verdict_on_failure="block"),
            VerificationCriterion(criterion="Checklists complete.", verdict_on_failure="note"),
        ],
        active_state={"current_task": "Refactor", "status": "in_progress"},
        procedural_steps=[
            "Read invariants.",
            "Confirm clean worktree.",
            "Surface blockers.",
        ],
        reflection_cues=["Did I route instead of executing?"],
    )


def profile(markup: str, scaffold: str) -> ModelProfile:
    return ModelProfile(
        name="test",
        wire_protocol="openai_chat" if markup == "markdown" else "bedrock_converse",
        markup_renderer=markup,
        scaffolding_style=scaffold,
        tool_schema_mode="strict_json" if markup == "markdown" else "flexible",
        reasoning_control=ReasoningControl(kind="effort", default="medium"),
        history_policy="preserve_opaque_items",
    )


class PromptRendererTests(unittest.TestCase):
    def test_declarative_has_no_cot_boilerplate(self):
        out = render_prompt(make_ir(), profile("markdown", "declarative"))
        self.assertIn("## Verification Criteria", out)
        self.assertNotIn("chain of thought", out.lower())
        self.assertNotIn("Let's think step by step", out.lower())

    def test_procedural_has_steps_and_reflection_cues(self):
        out = render_prompt(make_ir(), profile("markdown", "procedural"))
        self.assertIn("## Steps", out)
        self.assertIn("## On Failure", out)
        self.assertIn("reflect on the following", out.lower())

    def test_xml_renders_semantic_blocks(self):
        out = render_prompt(make_ir(), profile("xml", "procedural"))
        self.assertIn("<agent role=\"lead-engineer\">", out)
        self.assertIn("<role_goal>", out)
        self.assertIn("<hard_constraints>", out)
        self.assertIn("<verification_criteria>", out)
        self.assertIn("<active_state>", out)
        self.assertIn("<step>", out)
        self.assertIn("<cue>", out)

    def test_markdown_declarative_vs_xml_procedural_differ_in_markup_only(self):
        md = render_prompt(make_ir(), profile("markdown", "declarative"))
        xml = render_prompt(make_ir(), profile("xml", "procedural"))
        # Both carry the same semantic content; only the markup/scaffold differs.
        self.assertIn("Orchestrate the project.", md)
        self.assertIn("Orchestrate the project.", xml)
        self.assertNotEqual(md, xml)

    def test_ir_schema_rejects_missing_required_blocks(self):
        with self.assertRaises(ValueError):
            from_dict({"schema_version": 1, "role": "x"})  # missing role_goal/hard_constraints

    def test_ir_round_trip(self):
        ir = make_ir()
        data = ir.as_dict()
        reloaded = from_dict(data)
        self.assertEqual(reloaded.role, ir.role)
        self.assertEqual(reloaded.role_goal, ir.role_goal)
        self.assertEqual(len(reloaded.verification_criteria), 2)
        self.assertEqual(reloaded.verification_criteria[0].verdict_on_failure, "block")


if __name__ == "__main__":
    unittest.main()
