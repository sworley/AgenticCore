"""Provider wire adapter modules.

Importing this package registers the built-in adapters with the wire registry.
"""

from __future__ import annotations

from . import openai_chat, openai_responses, bedrock_converse, anthropic_messages  # noqa: F401

__all__ = ["openai_chat", "openai_responses", "bedrock_converse", "anthropic_messages"]
