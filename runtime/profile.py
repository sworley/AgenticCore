"""Declarative model-profile loading, validation, and resolution.

This module is the ONLY place profile semantics live. It never hardcodes a
model name; it maps a resolved profile name to behavior axes
(wire_protocol, markup_renderer, scaffolding_style, tool_schema_mode,
reasoning_control, history_policy).

Resolution precedence (highest wins):
    1. explicit session_flag passed by a caller (e.g. tests or
       model-distribution.sh --review --profile)
    2. per-agent `profile:` override supplied by a caller (resolver input; not
       currently emitted by sync-agents.sh into OpenCode/Codex adapters)
    3. ``default_profile`` in profiles.yaml
    4. built-in fallback (openai-medium)

This module resolves behavior axes for the harness runtime adapter layer; it
does not select a model/provider and is not consumed by the OpenCode/Codex agent
loops.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Mapping, Optional

import yaml
from jsonschema import Draft202012Validator, FormatChecker

_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schemas" / "model-profile.schema.json"
_REPO_ROOT = Path(__file__).resolve().parent.parent

# Built-in fallback if profiles.yaml is missing everything.
FALLBACK_PROFILE = "openai-medium"
SUPPORTED_WIRE_PROTOCOLS = ("openai_responses", "openai_chat", "bedrock_converse", "anthropic_messages")

# Legacy .agents/model-profile.yaml tier tokens -> new tier tokens.
LEGACY_TIER_MAP = {"strong": "reasoning", "mid": "general", "cheap": "mechanical"}


@dataclass(frozen=True)
class ReasoningControl:
    kind: str  # "effort" | "thinking_budget"
    default: Optional[str] = None  # effort level: low|medium|high
    escalation_on_verification_failure: bool = True
    budget_map: Mapping[str, int] = field(default_factory=dict)  # thinking_budget

    def as_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {"kind": self.kind}
        if self.kind == "effort":
            d["default"] = self.default
            d["escalation_on_verification_failure"] = self.escalation_on_verification_failure
        elif self.kind == "thinking_budget":
            d["budget_map"] = dict(self.budget_map)
        return d


@dataclass(frozen=True)
class ModelProfile:
    name: str
    wire_protocol: str
    markup_renderer: str
    scaffolding_style: str
    tool_schema_mode: str
    reasoning_control: ReasoningControl
    history_policy: str
    model: Optional[str] = None
    description: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "wire_protocol": self.wire_protocol,
            "markup_renderer": self.markup_renderer,
            "scaffolding_style": self.scaffolding_style,
            "tool_schema_mode": self.tool_schema_mode,
            "reasoning_control": self.reasoning_control.as_dict(),
            "history_policy": self.history_policy,
            "model": self.model,
            "description": self.description,
        }


@dataclass(frozen=True)
class Profiles:
    default_profile: str
    profiles: Mapping[str, ModelProfile]
    role_tiers: Mapping[str, str] = field(default_factory=dict)
    source_path: Optional[Path] = None

    def get(self, name: str) -> ModelProfile:
        """Return the named profile or raise KeyError."""
        return self.profiles[name]

    def resolve(self, name: Optional[str] = None) -> ModelProfile:
        """Resolve a profile name to a ModelProfile with fallback semantics."""
        if name and name in self.profiles:
            return self.profiles[name]
        if self.default_profile in self.profiles:
            return self.profiles[self.default_profile]
        return resolve_profile(None, {}, None)


# ---------------------------------------------------------------------------
# Schema validation
# ---------------------------------------------------------------------------

def _load_schema() -> dict[str, Any]:
    return json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))


def validate_document(doc: Mapping[str, Any], schema: Optional[dict[str, Any]] = None) -> list[str]:
    """Return a list of validation errors (empty list == valid)."""
    if schema is None:
        schema = _load_schema()
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    return [f"{'.'.join(str(p) for p in err.path)}: {err.message}" for err in validator.iter_errors(doc)]


def _coerce_reasoning_control(raw: Mapping[str, Any]) -> ReasoningControl:
    kind = raw.get("kind", "effort")
    if kind == "effort":
        return ReasoningControl(
            kind="effort",
            default=raw.get("default", "medium"),
            escalation_on_verification_failure=raw.get("escalation_on_verification_failure", True),
        )
    return ReasoningControl(
        kind="thinking_budget",
        budget_map=dict(raw.get("budget_map", {})),
        escalation_on_verification_failure=raw.get("escalation_on_verification_failure", True),
    )


def _coerce_profile(name: str, raw: Mapping[str, Any]) -> ModelProfile:
    return ModelProfile(
        name=name,
        wire_protocol=raw["wire_protocol"],
        markup_renderer=raw["markup_renderer"],
        scaffolding_style=raw["scaffolding_style"],
        tool_schema_mode=raw["tool_schema_mode"],
        reasoning_control=_coerce_reasoning_control(raw.get("reasoning_control", {})),
        history_policy=raw["history_policy"],
        model=raw.get("model"),
        description=raw.get("description", ""),
    )


def load_profiles(path: Optional[Path] = None) -> Profiles:
    """Load and validate profiles.yaml. Raises ValueError on schema failure."""
    p = path or (_REPO_ROOT / "profiles.yaml")
    if not p.exists():
        # Degenerate case: no profiles.yaml -> built-in fallback profile.
        return Profiles(
            default_profile=FALLBACK_PROFILE,
            profiles={FALLBACK_PROFILE: _fallback_profile()},
            source_path=None,
        )

    doc = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    errors = validate_document(doc)
    if errors:
        raise ValueError(f"profiles.yaml validation failed:\n  " + "\n  ".join(errors))

    profiles = {name: _coerce_profile(name, raw) for name, raw in doc["profiles"].items()}
    return Profiles(
        default_profile=doc.get("default_profile", FALLBACK_PROFILE),
        profiles=profiles,
        role_tiers=dict(doc.get("role_tiers", {})),
        source_path=p,
    )


def _fallback_profile() -> ModelProfile:
    """Minimal safe profile used only when no profiles.yaml is present."""
    return ModelProfile(
        name=FALLBACK_PROFILE,
        wire_protocol="openai_chat",
        markup_renderer="markdown",
        scaffolding_style="declarative",
        tool_schema_mode="strict_json",
        reasoning_control=ReasoningControl(kind="effort", default="medium"),
        history_policy="preserve_opaque_items",
        description="Built-in fallback (no profiles.yaml present).",
    )


# ---------------------------------------------------------------------------
# Resolution
# ---------------------------------------------------------------------------

def resolve_profile(
    session_flag: Optional[str],
    agent_override: Optional[str],
    default_profile: Optional[str] = None,
    profiles: Optional[Profiles] = None,
) -> ModelProfile:
    """Resolve the effective profile by precedence.

    Highest wins: session flag > per-agent override > default_profile > fallback.
    """
    if profiles is None:
        profiles = load_profiles()
    for candidate in (session_flag, agent_override):
        if candidate and candidate in profiles.profiles:
            return profiles.profiles[candidate]
    for name in (default_profile, profiles.default_profile):
        if name and name in profiles.profiles:
            return profiles.profiles[name]
    return profiles.profiles[FALLBACK_PROFILE]


def resolve_for_role(
    role: str,
    profiles: Optional[Profiles] = None,
    session_flag: Optional[str] = None,
    agent_override: Optional[str] = None,
) -> ModelProfile:
    """Resolve the profile for a specific role, honoring per-role tier -> model mapping."""
    return resolve_profile(session_flag, agent_override, None, profiles)


def is_placeholder_model(model: Optional[str]) -> bool:
    """A placeholder model (provider/*, *default*) means 'not set' -> session default."""
    if not model:
        return True
    lowered = model.lower()
    return "provider/" in lowered or "placeholder" in lowered or "default" in lowered


def apply_legacy_tier_tokens(role_tiers: Mapping[str, str]) -> dict[str, str]:
    """Normalize legacy strong/mid/cheap tier tokens to reasoning/general/mechanical."""
    return {role: LEGACY_TIER_MAP.get(tier, tier) for role, tier in role_tiers.items()}
