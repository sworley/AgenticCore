"""Prompt Renderer.

Compiles a PromptIR into provider markup (markdown or XML) with a scaffolding
style (declarative or procedural).

- markdown/declarative  -> outcome + verification criteria, no CoT boilerplate.
- xml/procedural        -> explicit step-by-step SOPs + post-error reflection cues.
"""

from __future__ import annotations

import html
from typing import Optional

from .prompt_ir import PromptIR
from .profile import ModelProfile


def _md_escape(text: str) -> str:
    return text


def _xml_escape(text: str) -> str:
    return html.escape(text, quote=True)


_ESCAPERS = {"markdown": _md_escape, "xml": _xml_escape}


def _bullet(markup: str, text: str) -> str:
    if markup == "xml":
        return f"    <item>{_xml_escape(text)}</item>"
    return f"- {_md_escape(text)}"


def _render_markdown_declarative(ir: PromptIR) -> str:
    lines: list[str] = []
    lines.append(f"# {ir.role}")
    lines.append("")
    lines.append("## Role & Objective")
    lines.append("")
    lines.append(_md_escape(ir.role_goal))
    lines.append("")

    if ir.workspace_context:
        lines.append("## Workspace Context")
        lines.append("")
        lines.extend(_bullet("markdown", c) for c in ir.workspace_context)
        lines.append("")

    lines.append("## Hard Constraints")
    lines.append("")
    lines.extend(_bullet("markdown", c) for c in ir.hard_constraints)
    lines.append("")

    if ir.verification_criteria:
        lines.append("## Verification Criteria")
        lines.append("")
        lines.append("The task is complete when all of the following hold:")
        lines.append("")
        for c in ir.verification_criteria:
            suffix = ""
            if c.verdict_on_failure == "block":
                suffix = " (must pass; a failure blocks the task)"
            elif c.verdict_on_failure == "note":
                suffix = " (failure should be surfaced as a note)"
            lines.append(_bullet("markdown", c.criterion + suffix))
        lines.append("")

    if ir.active_state:
        lines.append("## Active State")
        lines.append("")
        for k, v in ir.active_state.items():
            lines.append(f"- **{k}:** {_md_escape(str(v))}")
        lines.append("")

    if ir.procedural_steps:
        # Even declarative can carry an optional ordered checklist when present.
        lines.append("## Procedure")
        lines.append("")
        for i, step in enumerate(ir.procedural_steps, 1):
            lines.append(f"{i}. {_md_escape(step)}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _render_markdown_procedural(ir: PromptIR) -> str:
    lines: list[str] = []
    lines.append(f"# {ir.role}")
    lines.append("")
    lines.append(_md_escape(ir.role_goal))
    lines.append("")

    if ir.workspace_context:
        lines.append("## Workspace Context")
        lines.append("")
        lines.extend(_bullet("markdown", c) for c in ir.workspace_context)
        lines.append("")

    lines.append("## Hard Constraints")
    lines.append("")
    lines.extend(_bullet("markdown", c) for c in ir.hard_constraints)
    lines.append("")

    lines.append("## Steps")
    lines.append("")
    steps = ir.procedural_steps or [c.criterion for c in ir.verification_criteria]
    for i, step in enumerate(steps, 1):
        lines.append(f"{i}. {_md_escape(step)}")
    lines.append("")

    if ir.reflection_cues:
        lines.append("## On Failure")
        lines.append("")
        lines.append("If a step fails, reflect on the following before retrying:")
        lines.append("")
        lines.extend(_bullet("markdown", c) for c in ir.reflection_cues)
        lines.append("")

    if ir.active_state:
        lines.append("## Active State")
        lines.append("")
        for k, v in ir.active_state.items():
            lines.append(f"- **{k}:** {_md_escape(str(v))}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _render_xml(ir: PromptIR) -> str:
    parts: list[str] = []
    parts.append(f"<agent role=\"{_xml_escape(ir.role)}\">")
    parts.append("  <role_goal>")
    parts.append(f"    {_xml_escape(ir.role_goal)}")
    parts.append("  </role_goal>")

    if ir.workspace_context:
        parts.append("  <workspace_context>")
        parts.extend(_bullet("xml", c) for c in ir.workspace_context)
        parts.append("  </workspace_context>")

    parts.append("  <hard_constraints>")
    parts.extend(_bullet("xml", c) for c in ir.hard_constraints)
    parts.append("  </hard_constraints>")

    if ir.verification_criteria:
        parts.append("  <verification_criteria>")
        for c in ir.verification_criteria:
            parts.append(f"    <criterion verdict=\"{_xml_escape(c.verdict_on_failure or 'note')}\">")
            parts.append(f"      {_xml_escape(c.criterion)}")
            parts.append("    </criterion>")
        parts.append("  </verification_criteria>")

    if ir.procedural_steps:
        parts.append("  <procedure>")
        for step in ir.procedural_steps:
            parts.append(f"    <step>{_xml_escape(step)}</step>")
        parts.append("  </procedure>")

    if ir.reflection_cues:
        parts.append("  <reflection_cues>")
        for cue in ir.reflection_cues:
            parts.append(f"    <cue>{_xml_escape(cue)}</cue>")
        parts.append("  </reflection_cues>")

    if ir.active_state:
        parts.append("  <active_state>")
        for k, v in ir.active_state.items():
            parts.append(f"    <field name=\"{_xml_escape(k)}\">{_xml_escape(str(v))}</field>")
        parts.append("  </active_state>")

    parts.append("</agent>")
    return "\n".join(parts) + "\n"


def render_prompt(ir: PromptIR, profile: ModelProfile) -> str:
    """Render a PromptIR using the resolved profile's markup + scaffolding."""
    markup = profile.markup_renderer
    scaffolding = profile.scaffolding_style

    if markup == "xml":
        return _render_xml(ir)

    if scaffolding == "procedural":
        return _render_markdown_procedural(ir)
    return _render_markdown_declarative(ir)


def render_schema_tools(tools: list[dict], profile: ModelProfile) -> list[dict]:
    """Emit a tool-schema list matching the profile's tool_schema_mode.

    In strict_json mode, fills in ``additionalProperties: false`` and a complete
    ``required`` array (every declared property). Flexible mode returns tools as-is.
    """
    if profile.tool_schema_mode != "strict_json":
        return tools
    out = []
    for tool in tools:
        t = dict(tool)
        params = t.get("parameters")
        if isinstance(params, dict):
            p = dict(params)
            props = p.get("properties", {})
            p.setdefault("additionalProperties", False)
            # Ensure every declared property appears in `required`.
            required = list(p.get("required", []))
            for key in props:
                if key not in required:
                    required.append(key)
            p["required"] = sorted(required)
            t["parameters"] = p
        out.append(t)
    return out
