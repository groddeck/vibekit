"""${title}: vibekit application."""
from __future__ import annotations

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

from vibekit import AppConfig, create_app

from app.config import SYSTEM_PROMPT
from app.tools import tool_module_paths

_FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"

config = AppConfig(
    title="${title}",
    system_prompt=SYSTEM_PROMPT,
    tool_modules=tool_module_paths(),
    static_dir=_FRONTEND_DIST,
)

app = create_app(config)


def main() -> None:
    import uvicorn

    host = os.environ.get("VIBEKIT_HOST", "127.0.0.1")
    port = int(os.environ.get("VIBEKIT_PORT", "8910"))
    uvicorn.run("app.main:app", host=host, port=port, reload=True)


if __name__ == "__main__":
    main()
