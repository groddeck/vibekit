# vibekit

Runtime for "Vibe-Coding for X" apps. Provides:

- `Workspace`: filesystem-backed project with `state.json` for messages and items
- Items registry: typed JSON records the agent and UI both reference
- `@tool(...)` decorator: registers handlers and Anthropic-compatible JSON schemas
- Agent loop: streaming Claude tool-use loop emitting typed WebSocket events
- `create_app(config)`: FastAPI app factory with workspace REST + agent WS

See `vibekit-cli` for project scaffolding.

## Minimal example

```python
from vibekit import AppConfig, create_app, tool, ToolError

@tool(
    name="echo",
    description="Echo a message back.",
    input_schema={
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
    },
)
def echo(workspace, args):
    return {"echoed": args["text"]}

app = create_app(AppConfig(
    title="my-tool",
    system_prompt="You are a helpful assistant with one tool: echo.",
    tool_modules=[__name__],
))
```

## WebSocket event protocol

Events emitted from `/ws/workspaces/{id}/agent`:

- `{"type": "text_delta", "delta": "..."}`
- `{"type": "assistant_turn", "text": "...", "stop_reason": "..."}`
- `{"type": "tool_use", "id": ..., "name": ..., "input": {...}}`
- `{"type": "tool_result", "tool_use_id": ..., "name": ..., "output": {...}, "is_error": bool}`
- `{"type": "done"}`
- `{"type": "error", "message": "..."}`

Client sends `{"type": "prompt", "text": "..."}`.
