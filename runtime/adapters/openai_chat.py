"""OpenAI Chat Completions wire adapter.

Maps the canonical event log onto a Chat Completions ``messages`` array.

HARD RULE: opaque assistant reasoning is preserved across tool turns. For Chat
Completions the non-standard ``reasoning_content`` field is used; it is attached
to the assistant message carrying it and never stripped, so a later turn can
still see prior reasoning.
"""

from __future__ import annotations

import json
from typing import Any, Mapping, Optional

from ..profile import ModelProfile
from ..wire import WireAdapter, register_adapter


@register_adapter
class OpenAIChatAdapter(WireAdapter):
    protocol = "openai_chat"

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
        messages: list[dict[str, Any]] = []

        if system:
            messages.append({"role": "system", "content": system})
        instructions = prompt or system or ""
        if instructions and not messages:
            messages.append({"role": "system", "content": instructions})

        # Pending assistant message holding grouped tool_calls for the current turn.
        pending: Optional[dict[str, Any]] = None

        def flush() -> None:
            nonlocal pending
            if pending is not None:
                messages.append(pending)
                pending = None

        for ev in events:
            etype = ev.get("type")
            if etype == "user_intent":
                flush()
                messages.append({"role": "user", "content": ev.get("content", "")})
            elif etype == "assistant_message":
                flush()
                msg: dict[str, Any] = {"role": "assistant", "content": ev.get("content", "")}
                # Preserve reasoning verbatim (never dropped).
                if ev.get("reasoning") is not None:
                    msg["reasoning_content"] = ev["reasoning"] if isinstance(ev["reasoning"], str) else json.dumps(ev["reasoning"], default=str)
                messages.append(msg)
            elif etype == "assistant_reasoning":
                flush()
                # Reasoning alone: attach reasoning_content to a content-free
                # assistant message so it is preserved in the history.
                rc = ev.get("reasoning")
                messages.append({
                    "role": "assistant",
                    "content": "",
                    "reasoning_content": rc if isinstance(rc, str) else json.dumps(rc, default=str),
                })
            elif etype == "tool_call":
                if pending is None:
                    pending = {"role": "assistant", "content": None, "tool_calls": []}
                pending["tool_calls"].append({
                    "id": ev.get("tool_call_id", ""),
                    "type": "function",
                    "function": {
                        "name": ev.get("tool_name", ""),
                        "arguments": json.dumps(self.parse_tool_call_arguments(ev.get("arguments", {}))),
                    },
                })
            elif etype == "tool_result":
                flush()
                messages.append({
                    "role": "tool",
                    "tool_call_id": ev.get("tool_call_id", ""),
                    "content": ev.get("output", ""),
                })
        flush()

        request: dict[str, Any] = {"messages": messages}
        if model:
            request["model"] = model
        emitted_tools = self.emit_tools(tools, profile)
        if emitted_tools:
            request["tools"] = emitted_tools
            request["tool_choice"] = "auto"
        rc = profile.reasoning_control
        if rc.kind == "effort" and rc.default:
            request["reasoning_effort"] = rc.default
        return request
