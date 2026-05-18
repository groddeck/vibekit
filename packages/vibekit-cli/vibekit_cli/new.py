"""`vibekit new <name>`: scaffold a new app from a template."""
from __future__ import annotations

import shutil
from pathlib import Path

from ._util import TEMPLATES_DIR, copy_template, name_context


def run(name: str, template: str, target: str | None) -> int:
    parent = Path(target).resolve() if target else Path.cwd()
    dst = parent / name
    if dst.exists() and any(dst.iterdir()):
        print(f"error: {dst} already exists and is not empty.")
        return 2

    base_template = TEMPLATES_DIR / "minimal"
    if not base_template.exists():
        print(f"error: missing template at {base_template}")
        return 2

    ctx = {
        **name_context(name),
        "title": name,
    }
    dst.mkdir(parents=True, exist_ok=True)
    copy_template(base_template, dst, ctx)

    if template == "basic-files":
        from . import generate

        # Apply the files pack on top of the minimal template.
        generate.run("pack", "files", str(dst))

    print(f"\nCreated {dst}")
    print("\nNext steps:")
    print(f"  cd {dst.relative_to(Path.cwd()) if dst.is_relative_to(Path.cwd()) else dst}")
    print("  cp .env.example .env  # add your ANTHROPIC_API_KEY")
    print("  python -m venv .venv && source .venv/bin/activate")
    print("  pip install -e .")
    print("  cd frontend && npm install && cd ..")
    print("  vibekit dev")
    return 0
