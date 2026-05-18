"""Tool registry.

Each tool is a function decorated with `@tool(name, description, schema)`.
Handlers receive a `Workspace` and the tool args dict and return a
JSON-serializable dict.

The registry is process-global. To populate it, import the modules that
declare the tools (typically by listing them in `AppConfig.tool_modules`).
"""
from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import Any, Callable

from .workspace import Workspace


class ToolError(RuntimeError):
    """Raised by tool handlers to report a user-visible failure."""


class NotConfigured(ToolError):
    """Implemented but requires configuration the user hasn't provided."""


Handler = Callable[[Workspace, dict[str, Any]], dict[str, Any]]


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict[str, Any]
    handler: Handler


_REGISTRY: dict[str, Tool] = {}


def tool(
    name: str, description: str, input_schema: dict[str, Any]
) -> Callable[[Handler], Handler]:
    def deco(fn: Handler) -> Handler:
        if name in _REGISTRY:
            raise ValueError(f"tool already registered: {name}")
        _REGISTRY[name] = Tool(
            name=name,
            description=description,
            input_schema=input_schema,
            handler=fn,
        )
        return fn

    return deco


def get(name: str) -> Tool:
    if name not in _REGISTRY:
        raise KeyError(f"unknown tool: {name}")
    return _REGISTRY[name]


def all_tools() -> list[Tool]:
    return list(_REGISTRY.values())


def anthropic_tool_defs() -> list[dict[str, Any]]:
    """Shape tools for the Anthropic messages API."""
    return [
        {
            "name": t.name,
            "description": t.description,
            "input_schema": t.input_schema,
        }
        for t in _REGISTRY.values()
    ]


def dispatch(
    workspace: Workspace, name: str, arguments: dict[str, Any]
) -> dict[str, Any]:
    t = get(name)
    return t.handler(workspace, arguments or {})


def load_modules(module_paths: list[str]) -> None:
    """Import the listed modules so their @tool decorators run."""
    for mod in module_paths:
        importlib.import_module(mod)


def reset_registry() -> None:
    """Test helper: clear the registry."""
    _REGISTRY.clear()
