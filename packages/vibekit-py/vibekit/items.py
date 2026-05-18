"""Typed items registry stored in workspace state.json.

An item is the framework's only first-class object: a typed JSON record
identified by `id`. Apps declare their own `kind` strings (e.g. "video",
"note", "query", "result"). The framework neither knows nor cares what
they mean.

  Item = {
    "id":         str,              # unique within the workspace
    "kind":       str,              # app-declared
    "data":       dict,             # arbitrary kind-specific payload
    "file_path":  str | None,       # workspace-relative file (optional)
    "metadata":   dict,             # app-defined metadata
    "source":     str,              # "upload" | "tool:<name>" | "manual" | ...
    "created_at": float,
  }
"""
from __future__ import annotations

import time
import uuid
from typing import Any

from .workspace import Workspace


def _gen_id(kind: str) -> str:
    return f"{kind}-{uuid.uuid4().hex[:8]}"


def register_item(
    workspace: Workspace,
    *,
    kind: str,
    data: dict[str, Any] | None = None,
    id: str | None = None,
    file_path: str | None = None,
    metadata: dict[str, Any] | None = None,
    source: str = "manual",
) -> dict[str, Any]:
    """Register a new item or update an existing one (matched by id)."""
    state = workspace.load_state()
    items: list[dict[str, Any]] = state.setdefault("items", [])
    item_id = id if id is not None else (file_path if file_path else _gen_id(kind))
    entry = {
        "id": item_id,
        "kind": kind,
        "data": data or {},
        "file_path": file_path,
        "metadata": metadata or {},
        "source": source,
        "created_at": time.time(),
    }
    for i, existing in enumerate(items):
        if existing.get("id") == item_id:
            entry["created_at"] = existing.get("created_at", entry["created_at"])
            items[i] = entry
            break
    else:
        items.append(entry)
    workspace.save_state(state)
    return entry


def update_item(
    workspace: Workspace,
    item_id: str,
    *,
    data: dict[str, Any] | None = None,
    metadata: dict[str, Any] | None = None,
    file_path: str | None = None,
    kind: str | None = None,
) -> dict[str, Any] | None:
    state = workspace.load_state()
    items = state.get("items", [])
    for i, entry in enumerate(items):
        if entry.get("id") != item_id:
            continue
        if data is not None:
            entry["data"] = {**(entry.get("data") or {}), **data}
        if metadata is not None:
            entry["metadata"] = {**(entry.get("metadata") or {}), **metadata}
        if file_path is not None:
            entry["file_path"] = file_path
        if kind is not None:
            entry["kind"] = kind
        items[i] = entry
        workspace.save_state(state)
        return entry
    return None


def unregister_item(workspace: Workspace, item_id: str) -> dict[str, Any] | None:
    state = workspace.load_state()
    items = state.get("items", [])
    removed: dict[str, Any] | None = None
    kept: list[dict[str, Any]] = []
    for entry in items:
        if entry.get("id") == item_id and removed is None:
            removed = entry
            continue
        kept.append(entry)
    state["items"] = kept
    workspace.save_state(state)
    return removed


def get_item(workspace: Workspace, item_id: str) -> dict[str, Any] | None:
    for entry in workspace.load_state().get("items", []):
        if entry.get("id") == item_id:
            return entry
    return None


def list_items(workspace: Workspace, kind: str | None = None) -> list[dict[str, Any]]:
    items = workspace.load_state().get("items", [])
    if kind is None:
        return list(items)
    return [i for i in items if i.get("kind") == kind]
