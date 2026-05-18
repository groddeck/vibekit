"""Streaming Claude tool-use agent loop.

Yields typed event dicts (see README) and persists the message history to
the workspace's state.json so sessions can resume across page reloads.

The system prompt and model are configured per-app via `AppConfig`.
"""
from __future__ import annotations

import asyncio
import json
import os
from typing import Any, AsyncIterator, Callable

from .tools import ToolError, anthropic_tool_defs, dispatch
from .workspace import Workspace


_DEFAULT_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-5")


def _client():
    from anthropic import AsyncAnthropic

    return AsyncAnthropic()


def _block_to_input(block: Any) -> dict[str, Any]:
    """Project a response content block down to only the fields Anthropic
    accepts as input on the next turn. The SDK's `model_dump()` can include
    extra fields (e.g. `parsed_output`) that the API rejects with
    'Extra inputs are not permitted'.
    """
    btype = getattr(block, "type", None)
    if btype == "text":
        out: dict[str, Any] = {"type": "text", "text": getattr(block, "text", "")}
        citations = getattr(block, "citations", None)
        if citations:
            out["citations"] = (
                [c.model_dump(exclude_none=True) for c in citations]
                if hasattr(citations[0], "model_dump")
                else citations
            )
        return out
    if btype == "tool_use":
        return {
            "type": "tool_use",
            "id": block.id,
            "name": block.name,
            "input": block.input,
        }
    if btype == "thinking":
        out = {"type": "thinking", "thinking": getattr(block, "thinking", "")}
        sig = getattr(block, "signature", None)
        if sig:
            out["signature"] = sig
        return out
    if btype == "redacted_thinking":
        return {"type": "redacted_thinking", "data": getattr(block, "data", "")}
    return block.model_dump(exclude_none=True)


_ALLOWED_INPUT_BLOCK_KEYS = {
    "text": {"type", "text", "citations"},
    "tool_use": {"type", "id", "name", "input"},
    "tool_result": {"type", "tool_use_id", "content", "is_error"},
    "thinking": {"type", "thinking", "signature"},
    "redacted_thinking": {"type", "data"},
    "image": {"type", "source"},
    "document": {"type", "source", "title", "context", "citations"},
}


def _sanitize_block(block: Any) -> dict[str, Any] | None:
    if not isinstance(block, dict):
        return None
    btype = block.get("type")
    allowed = _ALLOWED_INPUT_BLOCK_KEYS.get(btype)
    if allowed is None:
        return None
    return {k: v for k, v in block.items() if k in allowed}


def _sanitize_history(messages: list[Any]) -> list[dict[str, Any]]:
    """Coerce previously-persisted messages to a shape the API accepts."""
    out: list[dict[str, Any]] = []
    for m in messages:
        if not isinstance(m, dict):
            continue
        role = m.get("role")
        content = m.get("content")
        if role not in ("user", "assistant"):
            continue
        if isinstance(content, str):
            out.append({"role": role, "content": content})
        elif isinstance(content, list):
            blocks = [b for b in (_sanitize_block(b) for b in content) if b is not None]
            if blocks:
                out.append({"role": role, "content": blocks})
    return out


def _persist_messages(workspace: Workspace, messages: list[dict[str, Any]]) -> None:
    """Update only the messages field, re-reading from disk so we don't
    clobber concurrent updates (e.g. items registered by tools)."""
    state = workspace.load_state()
    state["messages"] = messages
    workspace.save_state(state)


ToolResultHook = Callable[[Workspace, str, dict[str, Any]], None]


async def run_agent_turn(
    workspace: Workspace,
    user_message: str,
    *,
    system_prompt: str,
    model: str | None = None,
    max_iterations: int = 12,
    on_tool_result: ToolResultHook | None = None,
) -> AsyncIterator[dict[str, Any]]:
    """Run one user message through the agent, yielding event dicts.

    `model` precedence is the caller's responsibility (typically the FastAPI
    layer resolves workspace-level override -> app config -> env). If
    `model` is None we still fall back to the framework default.
    """
    client = _client()
    model = model or _DEFAULT_MODEL

    state = workspace.load_state()
    messages: list[dict[str, Any]] = _sanitize_history(state.get("messages") or [])
    messages.append({"role": "user", "content": user_message})
    _persist_messages(workspace, messages)

    tools = anthropic_tool_defs()

    for _ in range(max_iterations):
        text_pieces: list[str] = []
        try:
            async with client.messages.stream(
                model=model,
                max_tokens=8192,
                system=system_prompt,
                tools=tools,
                messages=messages,
            ) as stream:
                async for event in stream:
                    etype = getattr(event, "type", None)
                    if etype == "content_block_delta":
                        delta = getattr(event, "delta", None)
                        if delta is not None and getattr(delta, "type", None) == "text_delta":
                            text_pieces.append(delta.text)
                            yield {"type": "text_delta", "delta": delta.text}
                final_message = await stream.get_final_message()
        except Exception as e:
            yield {"type": "error", "message": f"anthropic call failed: {e}"}
            return

        assistant_blocks = [_block_to_input(b) for b in final_message.content]
        stop_reason = final_message.stop_reason or "end_turn"
        messages.append({"role": "assistant", "content": assistant_blocks})
        _persist_messages(workspace, messages)

        yield {
            "type": "assistant_turn",
            "text": "".join(text_pieces),
            "stop_reason": stop_reason,
        }

        if stop_reason != "tool_use":
            break

        tool_results: list[dict[str, Any]] = []
        for block in assistant_blocks:
            if block.get("type") != "tool_use":
                continue
            tu_id = block["id"]
            name = block["name"]
            tool_input = block.get("input") or {}

            yield {
                "type": "tool_use",
                "id": tu_id,
                "name": name,
                "input": tool_input,
            }

            try:
                result = await asyncio.to_thread(dispatch, workspace, name, tool_input)
                is_error = False
                content_str = json.dumps(result, default=str)
                emit_output: Any = result
            except ToolError as e:
                is_error = True
                content_str = str(e)
                emit_output = {"error": str(e)}
                result = None
            except Exception as e:
                is_error = True
                content_str = f"unexpected tool error: {e}"
                emit_output = {"error": str(e)}
                result = None

            tool_results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": tu_id,
                    "content": content_str,
                    "is_error": is_error,
                }
            )

            yield {
                "type": "tool_result",
                "tool_use_id": tu_id,
                "name": name,
                "output": emit_output,
                "is_error": is_error,
            }

            if not is_error and on_tool_result is not None and isinstance(result, dict):
                try:
                    on_tool_result(workspace, name, result)
                except Exception:
                    pass

        messages.append({"role": "user", "content": tool_results})
        _persist_messages(workspace, messages)
    else:
        yield {
            "type": "error",
            "message": f"max_iterations ({max_iterations}) reached without end_turn",
        }

    yield {"type": "done"}
