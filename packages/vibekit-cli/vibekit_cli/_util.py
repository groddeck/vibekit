"""Shared helpers for CLI subcommands."""
from __future__ import annotations

import re
import shutil
import string
from pathlib import Path
from typing import Iterable


TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"


def render(text: str, ctx: dict[str, str]) -> str:
    """Render `${name}` style placeholders. Missing keys are left intact."""
    return string.Template(text).safe_substitute(ctx)


def copy_template(
    src: Path, dst: Path, ctx: dict[str, str], skip: Iterable[str] = ()
) -> list[Path]:
    """Recursively copy `src` into `dst`, rendering text files and the
    target paths through `${var}` substitution. Returns the list of
    written files."""
    written: list[Path] = []
    skip_set = set(skip)
    for path in src.rglob("*"):
        if any(part in skip_set for part in path.parts):
            continue
        rel = path.relative_to(src)
        rendered_rel_str = render(str(rel), ctx)
        target = dst / rendered_rel_str
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico"}:
            shutil.copy2(path, target)
        else:
            content = path.read_text()
            target.write_text(render(content, ctx))
        written.append(target)
    return written


def name_context(name: str) -> dict[str, str]:
    """Build name variants for templates."""
    snake = re.sub(r"[^a-zA-Z0-9]+", "_", name).strip("_").lower() or "thing"
    pascal = "".join(p.capitalize() for p in snake.split("_"))
    camel = pascal[:1].lower() + pascal[1:]
    kebab = snake.replace("_", "-")
    return {
        "name": snake,
        "snake": snake,
        "Name": pascal,
        "Pascal": pascal,
        "camelName": camel,
        "kebab": kebab,
        "NAME_UPPER": snake.upper(),
    }


def find_app_root(start: Path) -> Path:
    """Walk up from `start` looking for a vibekit app marker (a
    `vibekit.toml` if present, otherwise an `app/main.py` next to a
    `frontend/`)."""
    p = start.resolve()
    for cur in [p, *p.parents]:
        if (cur / "vibekit.toml").exists():
            return cur
        if (cur / "app" / "main.py").exists() and (cur / "frontend").exists():
            return cur
    raise SystemExit(
        f"Could not find a vibekit app root from {start}. "
        "Run this command inside a directory created by `vibekit new`."
    )


def ensure_text_file_contains(
    path: Path, marker: str, insertion: str, *, after: bool = True
) -> bool:
    """Insert `insertion` into the file once if `marker` is absent."""
    text = path.read_text() if path.exists() else ""
    if insertion.strip() in text:
        return False
    if marker in text:
        new_text = text.replace(
            marker,
            (marker + "\n" + insertion) if after else (insertion + "\n" + marker),
            1,
        )
    else:
        new_text = text.rstrip() + "\n\n" + insertion + "\n"
    path.write_text(new_text)
    return True


def write_if_missing(path: Path, contents: str) -> bool:
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(contents)
    return True
