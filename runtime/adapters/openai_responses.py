"""OpenAI Responses API wire adapter.

Maps the canonical event log onto Responses API typed items:
message, reasoning, function_call, function_call_output.

HARD RULE: opaque ``reasoning`` items are preserved verbatim across tool turns.
They are emitted as ``{"type": "reasoning", ...}`` items and never rewritten or
dropped, so a later turn can still see prior reasoning.
"""

from __future__ import annotations

import json
from typing import Any, Mapping, Optional

from ..profile import ModelProfile
from ..wire import WireAdapter, register_adapter


def _reasoning_item(reasoning: Any) -> dict[str, Any]:
    # Preserve opaque reasoning verbatim. If a string, wrap for the API shape;
    # if an object, keep its keys intact (do not rewrite).
    if isinstance(reasoning, dict):
        item = dict(reasoning)
        item.setdefault("type", "reasoning")
        return item
    if isinstance(reasoning, str):
        return {"type": "reasoning", "summary": [{"type": "summary_text", "text": reasoning}]}
    return {"type": "reasoning", "summary": [{"type": "summary_text", "text": str(reasoning)}]}


@register_adapter
class OpenAIResponsesAdapter(WireAdapter):
    protocol = "openai_responses"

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
        input_items: list[dict[str, Any]] = []
        for ev in events:
            etype = ev.get("type")
            if etype == "user_intent":
                input_items.append({
                    "type": "message",
                    "role": "user",
                    "content": [{"type": "input_text", "text": ev.get("content", "")}],
                })
            elif etype == "assistant_message":
                input_items.append({
                    "type": "message",
                    "role": "assistant",
                    "content": [{"type": "output_text", "text": ev.get("content", "")}],
                })
            elif etype == "assistant_reasoning":
                # Preserved verbatim - never dropped/rewritten.
                input_items.append(_reasoning_item(ev.get("reasoning")))
            elif etype == "tool_call":
                input_items.append({
                    "type": "function_call",
                    "call_id": ev.get("tool_call_id", ""),
                    "name": ev.get("tool_name", ""),
                    "arguments": json.dumps(self.parse_tool_call_arguments(ev.get("arguments", {}))),
                })
            elif etype == "tool_result":
                input_items.append({
                    "type": "function_call_output",
                    "call_id": ev.get("tool_call_id", ""),
                    "output": ev.get("output", ""),
                })

        request: dict[str, Any] = {"input": input_items}
        if model:
            request["model"] = model
        instructions = prompt or system or ""
        if instructions:
            request["instructions"] = instructions

        emitted_tools = self.emit_tools(tools, profile)
        if emitted_tools:
            # Responses API: strict is per-tool; strict_json -> strict:true +
            # closed schema (additionalProperties:false, full required).
            if profile.tool_schema_mode == "strict_json":
                for t in emitted_tools:
                    t.setdefault("strict", True)
            request["tools"] = emitted_tools

        # reasoning control (effort) -> Responses API top-level reasoning.
        rc = profile.reasoning_control
        if rc.kind == "effort":
            request["reasoning"] = {"effort": rc.default or "medium", "summary": "auto"}

        return request
