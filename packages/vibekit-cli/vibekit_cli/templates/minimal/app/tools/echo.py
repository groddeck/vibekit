"""Example tool: echoes its input back. Replace or delete."""
from __future__ import annotations

from typing import Any

from vibekit import Workspace, tool


@tool(
    name="echo",
    description="Echo back the given text. Use this to verify the tool surface is wired up.",
    input_schema={
        "type": "object",
        "properties": {
            "text": {"type": "string", "description": "Anything to echo."},
        },
        "required": ["text"],
        "additionalProperties": False,
    },
)
def echo(workspace: Workspace, args: dict[str, Any]) -> dict[str, Any]:
    return {"echoed": args["text"]}
