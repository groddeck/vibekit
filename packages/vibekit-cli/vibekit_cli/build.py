"""`vibekit build`: build the frontend for production."""
from __future__ import annotations

import subprocess
from pathlib import Path

from ._util import find_app_root


def run(root: str) -> int:
    app_root = find_app_root(Path(root))
    frontend = app_root / "frontend"
    if not (frontend / "node_modules").exists():
        print("frontend/node_modules not found, running `npm install` first...")
        rc = subprocess.call(["npm", "install"], cwd=frontend)
        if rc != 0:
            return rc
    return subprocess.call(["npm", "run", "build"], cwd=frontend)
