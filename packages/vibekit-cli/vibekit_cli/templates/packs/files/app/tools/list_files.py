"""List files inside the workspace."""
from __future__ import annotations

from typing import Any

from vibekit import Workspace, tool


@tool(
    name="list_files",
    description="List files in a workspace directory (recursive). Use to discover what's available.",
    input_schema={
        "type": "object",
        "properties": {
            "path": {"type": "string", "default": ".", "description": "Workspace-relative dir."},
            "pattern": {"type": "string", "description": "Optional glob, e.g. **/*.md"},
        },
        "additionalProperties": False,
    },
)
def list_files(workspace: Workspace, args: dict[str, Any]) -> dict[str, Any]:
    rel_dir = args.get("path") or "."
    base = workspace.root if rel_dir in (".", "") else workspace.resolve(rel_dir)
    pattern = args.get("pattern") or "**/*"
    files: list[dict[str, Any]] = []
    for p in base.glob(pattern):
        if not p.is_file():
            continue
        try:
            rel = workspace.rel(p)
        except Exception:
            continue
        files.append({"path": rel, "size_bytes": p.stat().st_size})
    return {"files": files, "count": len(files)}
