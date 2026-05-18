"""vibekit CLI entry point."""
from __future__ import annotations

import argparse
import sys

from . import build as build_cmd
from . import dev as dev_cmd
from . import generate as gen_cmd
from . import new as new_cmd


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vibekit", description="vibekit framework CLI.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_new = sub.add_parser("new", help="Scaffold a new vibekit app.")
    p_new.add_argument("name", help="Project name (also the directory name).")
    p_new.add_argument(
        "--template",
        default="minimal",
        choices=["minimal", "basic-files"],
        help="Starter template (default: minimal).",
    )
    p_new.add_argument(
        "--target", default=None, help="Parent directory (default: cwd)."
    )

    for alias in ("generate", "g"):
        p_g = sub.add_parser(alias, help="Generate a tool, kind, panel, or pack.")
        p_g.add_argument(
            "kind",
            choices=["tool", "kind", "panel", "pack"],
            help="What to generate.",
        )
        p_g.add_argument("name", help="Generated thing's name (snake_case).")
        p_g.add_argument(
            "--root", default=".", help="App root directory (default: cwd)."
        )

    p_dev = sub.add_parser("dev", help="Run backend + frontend dev servers.")
    p_dev.add_argument("--root", default=".")
    p_dev.add_argument(
        "--backend-only", action="store_true", help="Skip starting Vite."
    )
    p_dev.add_argument(
        "--frontend-only", action="store_true", help="Skip starting uvicorn."
    )

    p_build = sub.add_parser("build", help="Build the frontend for production.")
    p_build.add_argument("--root", default=".")

    args = parser.parse_args(argv)

    if args.cmd == "new":
        return new_cmd.run(args.name, args.template, args.target)
    if args.cmd in ("generate", "g"):
        return gen_cmd.run(args.kind, args.name, args.root)
    if args.cmd == "dev":
        return dev_cmd.run(
            args.root,
            backend_only=args.backend_only,
            frontend_only=args.frontend_only,
        )
    if args.cmd == "build":
        return build_cmd.run(args.root)
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
