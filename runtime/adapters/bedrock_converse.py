"""Amazon Bedrock Converse wire adapter.

Maps the canonical event log onto Bedrock Converse content blocks:
text, toolUse, toolResult (and a preserved ``reasoning`` block for opaque
provider reasoning, which is not dropped).
"""

from __future__ import annotations

from typing import Any, Mapping, Optional

from ..profile import ModelProfile
from ..wire import WireAdapter, register_adapter


@register_adapter
class BedrockConverseAdapter(WireAdapter):
    protocol = "bedrock_converse"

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
            request["system"] = [{"text": instructions}]
        if model:
            request["modelId"] = model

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
                messages.append({"role": "user", "content": [{"text": ev.get("content", "")}]})
            elif etype == "assistant_message":
                flush_user()
                flush_assistant()
                messages.append({"role": "assistant", "content": [{"text": ev.get("content", "")}]})
            elif etype == "assistant_reasoning":
                flush_user()
                flush_assistant()
                reasoning = ev.get("reasoning")
                block = {"reasoning": reasoning if isinstance(reasoning, str) else reasoning}
                messages.append({"role": "assistant", "content": [block]})
            elif etype == "tool_call":
                flush_user()
                pending_assistant_blocks.append({
                    "toolUse": {
                        "toolUseId": ev.get("tool_call_id", ""),
                        "name": ev.get("tool_name", ""),
                        "input": self.parse_tool_call_arguments(ev.get("arguments", {})),
                    }
                })
            elif etype == "tool_result":
                flush_assistant()
                status = "error" if ev.get("is_error") else "success"
                tr: dict[str, Any] = {
                    "toolUseId": ev.get("tool_call_id", ""),
                    "content": ev.get("output", ""),
                    "status": status,
                }
                if ev.get("offload_ref"):
                    tr["offload_ref"] = ev["offload_ref"]
                pending_user_blocks.append({"toolResult": tr})
        flush_user()
        flush_assistant()

        request["messages"] = messages
        emitted_tools = self.emit_tools(tools, profile)
        if emitted_tools:
            request["toolConfig"] = {"tools": [{"toolSpec": {"name": t.get("name", ""), "description": t.get("description", ""), "inputSchema": t.get("parameters", {})}} for t in emitted_tools]}
        return request
