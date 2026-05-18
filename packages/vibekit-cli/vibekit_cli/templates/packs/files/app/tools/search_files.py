"""Substring search across workspace text files."""
from __future__ import annotations

from typing import Any

from vibekit import Workspace, tool


@tool(
    name="search_files",
    description="Find lines containing the given substring across workspace text files.",
    input_schema={
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            "pattern": {"type": "string", "default": "**/*"},
            "max_results": {"type": "integer", "default": 100, "minimum": 1, "maximum": 1000},
        },
        "required": ["query"],
        "additionalProperties": False,
    },
)
def search_files(workspace: Workspace, args: dict[str, Any]) -> dict[str, Any]:
    q = args["query"]
    pattern = args.get("pattern") or "**/*"
    limit = int(args.get("max_results") or 100)
    results: list[dict[str, Any]] = []
    for p in workspace.root.glob(pattern):
        if not p.is_file() or len(results) >= limit:
            continue
        try:
            text = p.read_text(errors="ignore")
        except Exception:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if q in line:
                results.append({"path": workspace.rel(p), "line": n, "text": line})
                if len(results) >= limit:
                    break
    return {"matches": results, "count": len(results)}
