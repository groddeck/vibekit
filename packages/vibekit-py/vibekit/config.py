"""App configuration."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .workspace import Workspace


UploadHandler = Callable[[Workspace, Path], dict[str, Any] | None]
"""Called after a file upload completes. Receives the workspace and the
written file path. Return a dict to merge into a registered item, or
None to leave the workspace state untouched. The dict may include keys
`id`, `kind`, `data`, `metadata`, `file_path`, `source`."""


ToolResultHook = Callable[[Workspace, str, dict[str, Any]], None]
"""Called after every successful tool result. Common use: setting a
"final" or "pinned" item on the workspace state."""


@dataclass
class AppConfig:
    """Configuration passed to `create_app`."""

    title: str = "vibekit-app"
    version: str = "0.1.0"

    system_prompt: str = (
        "You are a helpful assistant. Use the provided tools to fulfill "
        "the user's request."
    )
    model: str | None = None
    """App-wide default model. If None, falls back to the ANTHROPIC_MODEL env
    var, then the framework default. Per-workspace overrides take precedence
    when `allow_model_override` is True."""

    allow_model_override: bool = True
    """If True, individual workspaces can override the model via
    `PATCH /api/workspaces/{id}` (UI shows a model input). If False, the
    app-wide `model` is enforced."""

    max_iterations: int = 12

    tool_modules: list[str] = field(default_factory=list)
    """Importable Python module paths whose top-level @tool decorators
    should be loaded at startup."""

    upload_dir: str = "uploads"
    """Subdirectory inside each workspace where file uploads are saved."""

    on_upload: UploadHandler | None = None
    on_tool_result: ToolResultHook | None = None

    static_dir: Path | None = None
    """If set, the FastAPI app serves the built frontend from this
    directory at `/`. Pass `Path(__file__).parent.parent / "frontend" /
    "dist"` from your main.py."""

    cors_origins: list[str] = field(default_factory=lambda: ["*"])
