"""Helpers for reading model replies.

Gemini 3+ returns AIMessage.content as a LIST of blocks (text, thinking, ...),
OpenAI returns a plain string. message_text() handles both."""
from __future__ import annotations

from typing import Any


def content_text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
        return "".join(parts)
    return str(content)


def message_text(message: Any) -> str:
    return content_text(getattr(message, "content", message))
