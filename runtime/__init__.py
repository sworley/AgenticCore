"""AgenticCore runtime: thin provider adapters + prompt renderers.

Public surface:
  - ``load_profiles`` / ``resolve_profile`` / ``resolve_for_role`` (profiles.yaml)
  - ``render_prompt`` / ``render_schema_tools`` (Prompt IR -> markup)
  - ``EventLog`` / ``read_events`` / ``validate_events`` / ``offload_oversized``
  - ``get_adapter`` / ``adapt`` (provider wire adapters)
"""

from __future__ import annotations

# Importing the adapters package registers all built-in wire adapters.
from . import adapters  # noqa: F401
from .events import EventLog, offload_oversized, read_events, validate_events
from .profile import (
    FALLBACK_PROFILE,
    ModelProfile,
    Profiles,
    apply_legacy_tier_tokens,
    load_profiles,
    resolve_for_role,
    resolve_profile,
)
from .prompt_ir import PromptIR, from_dict as prompt_ir_from_dict, load_ir
from .prompt_renderer import render_prompt, render_schema_tools
from .wire import adapt, get_adapter

__all__ = [
    "FALLBACK_PROFILE",
    "ModelProfile",
    "Profiles",
    "EventLog",
    "PromptIR",
    "adapt",
    "apply_legacy_tier_tokens",
    "get_adapter",
    "load_ir",
    "load_profiles",
    "offload_oversized",
    "prompt_ir_from_dict",
    "read_events",
    "render_prompt",
    "render_schema_tools",
    "resolve_for_role",
    "resolve_profile",
    "validate_events",
]
