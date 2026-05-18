"""`vibekit dev`: run uvicorn + vite concurrently."""
from __future__ import annotations

import os
import signal
import subprocess
import sys
from pathlib import Path

from ._util import find_app_root


def run(root: str, *, backend_only: bool = False, frontend_only: bool = False) -> int:
    app_root = find_app_root(Path(root))
    procs: list[subprocess.Popen] = []

    env = os.environ.copy()

    if not frontend_only:
        backend = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--reload",
             "--host", env.get("VIBEKIT_HOST", "127.0.0.1"),
             "--port", env.get("VIBEKIT_PORT", "8910")],
            cwd=app_root,
            env=env,
        )
        procs.append(backend)

    if not backend_only:
        frontend_dir = app_root / "frontend"
        if (frontend_dir / "node_modules").exists():
            frontend = subprocess.Popen(
                ["npm", "run", "dev"],
                cwd=frontend_dir,
                env=env,
            )
            procs.append(frontend)
        else:
            print(
                "frontend/node_modules not found; skipping vite. "
                "Run `cd frontend && npm install` first.",
                file=sys.stderr,
            )

    if not procs:
        print("nothing to run; pass --backend-only or --frontend-only correctly.")
        return 1

    def _stop(*_):
        for p in procs:
            try:
                p.terminate()
            except Exception:
                pass
    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    try:
        # Wait for any process to exit; then bring everything down.
        while True:
            for p in procs:
                if p.poll() is not None:
                    _stop()
                    break
            else:
                try:
                    procs[0].wait(timeout=1.0)
                except subprocess.TimeoutExpired:
                    continue
                break
    finally:
        for p in procs:
            try:
                p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                p.kill()
    return 0
