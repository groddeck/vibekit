"""`vibekit generate <kind> <name>`: scaffold tools, item kinds, panels, packs."""
from __future__ import annotations

from pathlib import Path

from ._util import (
    TEMPLATES_DIR,
    copy_template,
    ensure_text_file_contains,
    find_app_root,
    name_context,
    render,
    write_if_missing,
)


def run(kind: str, name: str, root: str) -> int:
    app_root = find_app_root(Path(root))
    if kind == "tool":
        return _generate_tool(app_root, name)
    if kind == "kind":
        return _generate_kind(app_root, name)
    if kind == "panel":
        return _generate_panel(app_root, name)
    if kind == "pack":
        return _generate_pack(app_root, name)
    print(f"unknown generator: {kind}")
    return 2


def _generate_tool(app_root: Path, name: str) -> int:
    ctx = name_context(name)
    snake = ctx["snake"]
    target = app_root / "app" / "tools" / f"{snake}.py"
    template = (TEMPLATES_DIR / "snippets" / "tool.py.tmpl").read_text()
    rendered = render(template, ctx)
    if write_if_missing(target, rendered):
        print(f"  create  {target.relative_to(app_root)}")
    else:
        print(f"  exists  {target.relative_to(app_root)} (skipped)")

    init_path = app_root / "app" / "tools" / "__init__.py"
    insertion = f"        \"app.tools.{snake}\","
    if ensure_text_file_contains(
        init_path, "    return [", insertion, after=True
    ):
        print(f"  modify  {init_path.relative_to(app_root)}")

    print(f"\nTool `{snake}` registered. It currently raises NotImplementedError.")
    print("Edit its handler and update its description/input_schema.")
    return 0


def _generate_kind(app_root: Path, name: str) -> int:
    ctx = name_context(name)
    snake = ctx["snake"]
    helpers_path = app_root / "app" / "kinds" / f"{snake}.py"
    helpers_template = (TEMPLATES_DIR / "snippets" / "kind_py.py.tmpl").read_text()
    if write_if_missing(helpers_path, render(helpers_template, ctx)):
        print(f"  create  {helpers_path.relative_to(app_root)}")
        write_if_missing(helpers_path.parent / "__init__.py", "")

    renderer_path = app_root / "frontend" / "src" / "items" / f"{snake}.tsx"
    renderer_template = (TEMPLATES_DIR / "snippets" / "kind_renderer.tsx.tmpl").read_text()
    if write_if_missing(renderer_path, render(renderer_template, ctx)):
        print(f"  create  {renderer_path.relative_to(app_root)}")

    app_tsx = app_root / "frontend" / "src" / "App.tsx"
    import_line = f'import {ctx["Pascal"]}Item from "./items/{snake}";'
    register_line = f'    {snake}: (props) => <{ctx["Pascal"]}Item {{...(props as any)}} />,'
    if app_tsx.exists():
        text = app_tsx.read_text()
        if import_line not in text:
            text = import_line + "\n" + text
            app_tsx.write_text(text)
            print(f"  modify  {app_tsx.relative_to(app_root)} (import)")
        if register_line.strip() not in text:
            text = app_tsx.read_text()
            marker = "itemRenderers: {"
            if marker in text:
                text = text.replace(marker, marker + "\n" + register_line, 1)
                app_tsx.write_text(text)
                print(f"  modify  {app_tsx.relative_to(app_root)} (renderer)")

    print(
        f"\nKind `{snake}` ready. Use register_{snake}(workspace, ...) from your tools, "
        f"and items of kind=\"{snake}\" will render via the new renderer."
    )
    return 0


def _generate_panel(app_root: Path, name: str) -> int:
    ctx = name_context(name)
    snake = ctx["snake"]
    pascal = ctx["Pascal"]
    target = app_root / "frontend" / "src" / "panels" / f"{pascal}.tsx"
    template = (TEMPLATES_DIR / "snippets" / "panel.tsx.tmpl").read_text()
    if write_if_missing(target, render(template, ctx)):
        print(f"  create  {target.relative_to(app_root)}")
    print(f"\nPanel created. Drop it into a slot in App.tsx, e.g.:")
    print(f'  <Slot name="rightMid"><{pascal}Panel/></Slot>')
    return 0


def _generate_pack(app_root: Path, name: str) -> int:
    pack_dir = TEMPLATES_DIR / "packs" / name
    if not pack_dir.exists():
        print(f"unknown pack: {name}")
        print(f"available: {sorted(p.name for p in (TEMPLATES_DIR / 'packs').iterdir() if p.is_dir())}")
        return 2
    ctx = name_context(name)
    written = copy_template(pack_dir, app_root, ctx, skip={"_register"})
    for path in written:
        print(f"  copy   {path.relative_to(app_root)}")

    register_file = pack_dir / "_register"
    if register_file.exists():
        instructions = register_file.read_text()
        print("\nNext steps for this pack:")
        print(instructions.strip())
    return 0
