"""Anthropic Messages API wire adapter.

Maps the canonical event log onto Anthropic Messages content blocks:
text, thinking, tool_use, tool_result.
"""

from __future__ import annotations

from typing import Any, Mapping, Optional

from ..profile import ModelProfile
from ..wire import WireAdapter, register_adapter


@register_adapter
class AnthropicMessagesAdapter(WireAdapter):
    protocol = "anthropic_messages"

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
        instructions = prompt or system or ""
        request: dict[str, Any] = {}
        if instructions:
            request["system"] = instructions
        if model:
            request["model"] = model

        messages: list[dict[str, Any]] = []
        pending_assistant_blocks: list[dict[str, Any]] = []
        pending_user_blocks: list[dict[str, Any]] = []

        def flush_assistant() -> None:
            nonlocal pending_assistant_blocks
            if pending_assistant_blocks:
                messages.append({"role": "assistant", "content": pending_assistant_blocks})
                pending_assistant_blocks = []

        def flush_user() -> None:
            nonlocal pending_user_blocks
            if pending_user_blocks:
                messages.append({"role": "user", "content": pending_user_blocks})
                pending_user_blocks = []

        for ev in events:
            etype = ev.get("type")
            if etype == "user_intent":
                flush_user()
                flush_assistant()
                messages.append({"role": "user", "content": [{"type": "text", "text": ev.get("content", "")}]})
            elif etype == "assistant_message":
                flush_user()
                flush_assistant()
                messages.append({"role": "assistant", "content": [{"type": "text", "text": ev.get("content", "")}]})
            elif etype == "assistant_reasoning":
                flush_user()
                flush_assistant()
                reasoning = ev.get("reasoning")
                messages.append({"role": "assistant", "content": [{"type": "thinking", "thinking": reasoning if isinstance(reasoning, str) else str(reasoning)}]})
            elif etype == "tool_call":
                flush_user()
                pending_assistant_blocks.append({
                    "type": "tool_use",
                    "id": ev.get("tool_call_id", ""),
                    "name": ev.get("tool_name", ""),
                    "input": self.parse_tool_call_arguments(ev.get("arguments", {})),
                })
            elif etype == "tool_result":
                flush_assistant()
                tr: dict[str, Any] = {
                    "type": "tool_result",
                    "tool_use_id": ev.get("tool_call_id", ""),
                    "content": ev.get("output", ""),
                }
                if ev.get("is_error"):
                    tr["is_error"] = True
                pending_user_blocks.append(tr)
        flush_user()
        flush_assistant()

        request["messages"] = messages
        emitted_tools = self.emit_tools(tools, profile)
        if emitted_tools:
            request["tools"] = [{"name": t.get("name", ""), "description": t.get("description", ""), "input_schema": t.get("parameters", {})} for t in emitted_tools]
        rc = profile.reasoning_control
        if rc.kind == "thinking_budget":
            budget = rc.budget_map.get(rc.default or "medium", 0)
            if budget:
                request["thinking"] = {"type": "enabled", "budget_tokens": budget}
        return request
