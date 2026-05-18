"""Read a text file from the workspace."""
from __future__ import annotations

from typing import Any

from vibekit import ToolError, Workspace, tool

_MAX_BYTES = 256 * 1024


@tool(
    name="read_file",
    description="Read the contents of a text file inside the workspace. Returns up to 256KB.",
    input_schema={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Workspace-relative path."},
        },
        "required": ["path"],
        "additionalProperties": False,
    },
)
def read_file(workspace: Workspace, args: dict[str, Any]) -> dict[str, Any]:
    try:
        abs_path = workspace.resolve(args["path"])
    except ValueError as e:
        raise ToolError(str(e))
    if not abs_path.exists() or not abs_path.is_file():
        raise ToolError(f"file not found: {args['path']}")
    data = abs_path.read_bytes()[:_MAX_BYTES]
    try:
        return {"path": args["path"], "content": data.decode("utf-8")}
    except UnicodeDecodeError:
        return {
            "path": args["path"],
            "content_b64": data.hex(),
            "encoding": "hex",
            "warning": "file is not utf-8; returned hex",
        }
