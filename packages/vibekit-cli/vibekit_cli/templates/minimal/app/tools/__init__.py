"""Tool registration. The framework imports these modules at startup."""


def tool_module_paths() -> list[str]:
    """Importable paths whose top-level @tool decorators should run.

    `vibekit g tool <name>` appends to this list automatically."""
    return [
        "app.tools.echo",
    ]
