"""Workspace: filesystem-backed project with state.json.

A workspace owns:
  workspaces/<id>/
    state.json   - persistent KV: messages, items, plus app-defined fields
    <subdirs>    - app-defined; use `workspace.dir(name)` to get/create

The framework knows nothing about "assets", "videos", or any domain
shape. Apps store typed items in `state["items"]` (see items.py) and
manage their own subdirectories.
"""
from __future__ import annotations

import json
import os
import re
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_WORKSPACES_ROOT_ENV = "VIBEKIT_WORKSPACES_DIR"


def workspaces_root() -> Path:
    root = Path(os.environ.get(_WORKSPACES_ROOT_ENV, "./workspaces")).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def _slug(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", name).strip("-").lower()
    return s or "workspace"


@dataclass
class Workspace:
    id: str
    name: str
    root: Path
    state_path: Path

    def dir(self, name: str) -> Path:
        """Get-or-create a subdirectory under the workspace root."""
        p = self.root / name
        p.mkdir(parents=True, exist_ok=True)
        return p

    def load_state(self) -> dict[str, Any]:
        if not self.state_path.exists():
            return _empty_state(self.id, self.name)
        return json.loads(self.state_path.read_text())

    def save_state(self, state: dict[str, Any]) -> None:
        state["updated_at"] = time.time()
        tmp = self.state_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(state, indent=2, default=str))
        tmp.replace(self.state_path)

    def resolve(self, rel_path: str) -> Path:
        """Resolve a workspace-relative path safely (no escape)."""
        if not rel_path:
            raise ValueError("path must not be empty")
        p = (self.root / rel_path).resolve()
        if not str(p).startswith(str(self.root.resolve())):
            raise ValueError(f"path escapes workspace root: {rel_path}")
        return p

    def rel(self, path: Path) -> str:
        return str(path.resolve().relative_to(self.root.resolve()))

    def to_dict(self) -> dict[str, Any]:
        state = self.load_state()
        return {
            "id": self.id,
            "name": self.name,
            "created_at": state.get("created_at"),
            "updated_at": state.get("updated_at"),
            "item_count": len(state.get("items", [])),
        }


def _empty_state(workspace_id: str, name: str) -> dict[str, Any]:
    now = time.time()
    return {
        "id": workspace_id,
        "name": name,
        "created_at": now,
        "updated_at": now,
        "items": [],
        "messages": [],
    }


def create_workspace(name: str | None = None) -> Workspace:
    name = name or f"workspace-{time.strftime('%Y%m%d-%H%M%S')}"
    wid = f"{_slug(name)}-{uuid.uuid4().hex[:6]}"
    root = workspaces_root() / wid
    root.mkdir(parents=True, exist_ok=True)
    workspace = Workspace(
        id=wid,
        name=name,
        root=root,
        state_path=root / "state.json",
    )
    workspace.save_state(_empty_state(wid, name))
    return workspace


def get_workspace(workspace_id: str) -> Workspace:
    root = workspaces_root() / workspace_id
    if not root.exists():
        raise FileNotFoundError(f"workspace not found: {workspace_id}")
    state_path = root / "state.json"
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    return Workspace(
        id=workspace_id,
        name=state.get("name", workspace_id),
        root=root,
        state_path=state_path,
    )


def list_workspaces() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for p in sorted(workspaces_root().iterdir()):
        if not p.is_dir():
            continue
        try:
            out.append(get_workspace(p.name).to_dict())
        except Exception:
            continue
    return sorted(out, key=lambda d: d.get("updated_at") or 0, reverse=True)
