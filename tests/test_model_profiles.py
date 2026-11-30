"""Model profile schema + resolution tests."""

import unittest
from pathlib import Path

from _path import REPO_ROOT  # noqa: F401

from runtime.profile import (
    FALLBACK_PROFILE,
    apply_legacy_tier_tokens,
    load_profiles,
    resolve_for_role,
    resolve_profile,
    validate_document,
)
from runtime import adapters  # noqa: F401  (register wire adapters not needed here)


class ModelProfileTests(unittest.TestCase):
    def test_default_profile_is_openai_medium(self):
        profiles = load_profiles(REPO_ROOT / "profiles.yaml")
        self.assertEqual(profiles.default_profile, "openai-medium")

    def test_ships_expected_profiles(self):
        profiles = load_profiles(REPO_ROOT / "profiles.yaml")
        for name in ("openai-fast", "openai-medium", "openai-reasoning", "bedrock-claude"):
            self.assertIn(name, profiles.profiles, f"missing profile {name}")

    def test_openai_reasoning_uses_responses_protocol(self):
        profiles = load_profiles(REPO_ROOT / "profiles.yaml")
        self.assertEqual(profiles.profiles["openai-reasoning"].wire_protocol, "openai_responses")
        self.assertEqual(profiles.profiles["openai-reasoning"].tool_schema_mode, "strict_json")
        self.assertEqual(profiles.profiles["openai-reasoning"].history_policy, "preserve_opaque_items")

    def test_bedrock_claude_is_procedural_xml_compat(self):
        profiles = load_profiles(REPO_ROOT / "profiles.yaml")
        p = profiles.profiles["bedrock-claude"]
        self.assertEqual(p.markup_renderer, "xml")
        self.assertEqual(p.scaffolding_style, "procedural")
        self.assertEqual(p.history_policy, "compact_and_rewrite")
        self.assertEqual(p.reasoning_control.kind, "thinking_budget")

    def test_resolve_precedence_session_flag_wins(self):
        profiles = load_profiles(REPO_ROOT / "profiles.yaml")
        resolved = resolve_profile("openai-reasoning", "openai-fast", "openai-medium", profiles)
        self.assertEqual(resolved.name, "openai-reasoning")

    def test_resolve_precedence_agent_override_beats_default(self):
        profiles = load_profiles(REPO_ROOT / "profiles.yaml")
        resolved = resolve_profile(None, "openai-fast", "openai-medium", profiles)
        self.assertEqual(resolved.name, "openai-fast")

    def test_resolve_precedence_default_profile(self):
        profiles = load_profiles(REPO_ROOT / "profiles.yaml")
        resolved = resolve_profile(None, None, None, profiles)
        self.assertEqual(resolved.name, "openai-medium")

    def test_resolve_unknown_agent_override_falls_through(self):
        profiles = load_profiles(REPO_ROOT / "profiles.yaml")
        resolved = resolve_profile(None, "does-not-exist", None, profiles)
        self.assertEqual(resolved.name, "openai-medium")

    def test_legacy_tier_tokens_mapped(self):
        mapped = apply_legacy_tier_tokens({"lead-engineer": "strong", "docs-engineer": "mid", "docs-reviewer": "cheap"})
        self.assertEqual(mapped["lead-engineer"], "reasoning")
        self.assertEqual(mapped["docs-engineer"], "general")
        self.assertEqual(mapped["docs-reviewer"], "mechanical")

    def test_profiles_yaml_is_valid_against_schema(self):
        import yaml
        doc = yaml.safe_load((REPO_ROOT / "profiles.yaml").read_text(encoding="utf-8"))
        errors = validate_document(doc)
        self.assertEqual(errors, [], "profiles.yaml failed schema validation")

    def test_fallback_when_no_profiles_yaml(self):
        resolved = resolve_profile(None, None, None, load_profiles(Path("/nonexistent/profiles.yaml")))
        self.assertEqual(resolved.name, FALLBACK_PROFILE)


if __name__ == "__main__":
    unittest.main()
