"""Provider wire adapter base + registry.

A WireAdapter is a THIN translation layer. It converts the canonical event log
into a provider payload and normalizes tool-call argument parsing. It does NOT
implement an agent loop (opencode/codex remain the loop).

Hard rule enforced by OpenAI-family adapters: opaque provider reasoning items
are preserved verbatim across tool turns - never silently dropped or rewritten.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Mapping, Optional

from .profile import ModelProfile
from .prompt_renderer import render_schema_tools


class WireAdapter(ABC):
    protocol: str = ""

    @abstractmethod
    def build_request(
        self,
        events: list[Mapping[str, Any]],
        *,
        tools: list[dict],
        profile: ModelProfile,
        model: Optional[str] = None,
        system: Optional[str] = None,
        prompt: Optional[str] = None,
    ) -> dict[str, Any]:
        ...

    def parse_tool_call_arguments(self, raw_args: Any) -> dict[str, Any]:
        """Normalize incoming tool-call arguments to a dict."""
        import json
        if isinstance(raw_args, dict):
            return raw_args
        if isinstance(raw_args, str):
            try:
                parsed = json.loads(raw_args)
                return parsed if isinstance(parsed, dict) else {"value": parsed}
            except (ValueError, TypeError):
                return {"value": raw_args}
        return {"value": raw_args}

    def emit_tools(self, tools: list[dict], profile: ModelProfile) -> list[dict]:
        return render_schema_tools(tools, profile)


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

_REGISTRY: dict[str, type[WireAdapter]] = {}


def register_adapter(adapter_cls: type[WireAdapter]) -> type[WireAdapter]:
    _REGISTRY[adapter_cls.protocol] = adapter_cls
    return adapter_cls


def get_adapter(wire_protocol: str) -> WireAdapter:
    if wire_protocol not in _REGISTRY:
        # anthropic_messages and bedrock_converse share the Claude content-block shape.
        if wire_protocol == "anthropic_messages":
            wire_protocol = "bedrock_converse"
        if wire_protocol not in _REGISTRY:
            raise KeyError(f"no wire adapter registered for protocol: {wire_protocol!r}")
    return _REGISTRY[wire_protocol]()


def adapt(
    wire_protocol: str,
    events: list[Mapping[str, Any]],
    *,
    tools: list[dict],
    profile: ModelProfile,
    model: Optional[str] = None,
    system: Optional[str] = None,
    prompt: Optional[str] = None,
) -> dict[str, Any]:
    return get_adapter(wire_protocol).build_request(
        events, tools=tools, profile=profile, model=model, system=system, prompt=prompt
    )
