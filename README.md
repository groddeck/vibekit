# vibekit

A framework for building "vibe-coded" tools -- describe what you want in natural language, and a Claude agent does the work using typed tools in a managed workspace. vibekit gives you the agent loop, the workspace model, the WebSocket streaming protocol, and a React UI shell so you can focus on your domain tools.

## Packages

| Package | Description |
| --- | --- |
| [`vibekit`](packages/vibekit-py/) | Python runtime: `Workspace`, `@tool(...)` decorator, streaming Claude agent loop, `create_app()` FastAPI factory |
| [`vibekit-cli`](packages/vibekit-cli/) | `vibekit new`, `vibekit g`, `vibekit dev`, `vibekit build` -- Rails-style scaffolding for vibekit apps |
| [`@vibekit/ui`](packages/vibekit-ui/) | React shell: `<VibeApp>`, `<Shell>`, `<Chat>`, `<PromptForm>`, `<ToolCallLog>`, `<ItemsByKind>`, `useVibekit()` hook |

## Quickstart

```bash
pip install vibekit vibekit-cli
vibekit new my-tool
cd my-tool
vibekit dev
```

## How it works

1. **Define tools** with `@tool(...)` -- each tool is a function that takes a workspace and args, does domain work, and returns a result dict.
2. **Configure your app** with `AppConfig` -- title, system prompt, tool modules, model, etc.
3. **`create_app(config)`** gives you a FastAPI app with REST endpoints for workspace CRUD, file uploads, and a WebSocket endpoint that streams a Claude tool-use loop.
4. **The UI** connects over WebSocket and renders the agent conversation, tool calls, and your custom item renderers in a slotted layout.

## Minimal example

```python
from vibekit import AppConfig, create_app, tool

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

## Development

```bash
git clone https://github.com/groddeck/vibekit.git
cd vibekit

# Python packages (editable installs)
python3 -m venv .venv
source .venv/bin/activate
pip install -e packages/vibekit-py
pip install -e packages/vibekit-cli

# UI package
cd packages/vibekit-ui
npm install
```

## License

MIT
