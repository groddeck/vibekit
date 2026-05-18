"""vibekit: framework for building "Vibe-Coding for X" tools."""
from __future__ import annotations

from .agent import run_agent_turn
from .app import create_app
from .config import AppConfig
from .items import (
    get_item,
    list_items,
    register_item,
    unregister_item,
    update_item,
)
from .tools import (
    NotConfigured,
    Tool,
    ToolError,
    all_tools,
    anthropic_tool_defs,
    dispatch,
    load_modules,
    tool,
)
from .workspace import (
    Workspace,
    create_workspace,
    get_workspace,
    list_workspaces,
    workspaces_root,
)

__all__ = [
    "AppConfig",
    "NotConfigured",
    "Tool",
    "ToolError",
    "Workspace",
    "all_tools",
    "anthropic_tool_defs",
    "create_app",
    "create_workspace",
    "dispatch",
    "get_item",
    "get_workspace",
    "list_items",
    "list_workspaces",
    "load_modules",
    "register_item",
    "run_agent_turn",
    "tool",
    "unregister_item",
    "update_item",
    "workspaces_root",
]
