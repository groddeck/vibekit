"""Write a text file into the workspace and register it as a `file` item."""
from __future__ import annotations

from typing import Any

from vibekit import ToolError, Workspace, register_item, tool


@tool(
    name="write_file",
    description="Create or overwrite a text file inside the workspace. Registers a `file` item.",
    input_schema={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Workspace-relative path."},
            "content": {"type": "string"},
        },
        "required": ["path", "content"],
        "additionalProperties": False,
    },
)
def write_file(workspace: Workspace, args: dict[str, Any]) -> dict[str, Any]:
    try:
        abs_path = workspace.resolve(args["path"])
    except ValueError as e:
        raise ToolError(str(e))
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    abs_path.write_text(args["content"])
    rel = workspace.rel(abs_path)
    register_item(
        workspace,
        kind="file",
        id=rel,
        file_path=rel,
        metadata={"size_bytes": abs_path.stat().st_size},
        source="tool:write_file",
    )
    return {"path": rel, "size_bytes": abs_path.stat().st_size}
