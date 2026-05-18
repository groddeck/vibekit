# ${title}

A vibekit app. The framework owns the workspace, the agent loop, and the chat UI; you own the tools and the panels.

## Run

```bash
cp .env.example .env  # add your ANTHROPIC_API_KEY
python -m venv .venv && source .venv/bin/activate
pip install -e .
cd frontend && npm install && cd ..

vibekit dev   # backend + vite
```

## Add tools / kinds / panels

```bash
vibekit g tool fetch_url
vibekit g kind dataset
vibekit g panel datasetTable
vibekit g pack files   # bundled file tools + tree panel
```

## Layout

- `app/main.py` — `vibekit.create_app(...)` entry point
- `app/config.py` — system prompt and config knobs
- `app/tools/` — your `@tool` handlers (one per file)
- `app/kinds/` — typed wrappers around `register_item` per item kind
- `frontend/src/App.tsx` — slot composition
- `frontend/src/items/` — per-kind item renderers
- `frontend/src/panels/` — domain panels you drop into slots
