"""FastAPI app factory.

Routes mounted under `/api/workspaces` plus `/ws/workspaces/{id}/agent`.
Apps add their own routes by accessing the returned FastAPI instance.
"""
from __future__ import annotations

import json
import mimetypes
from pathlib import Path
from typing import Any

from fastapi import (
    FastAPI,
    HTTPException,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import agent as agent_module
from . import items as items_module
from .config import AppConfig
from .tools import load_modules
from .agent import _DEFAULT_MODEL  # noqa: F401  (re-used to compute effective model)
from .workspace import (
    Workspace,
    create_workspace,
    get_workspace,
    list_workspaces,
)


def create_app(config: AppConfig) -> FastAPI:
    """Build a FastAPI app from the given config.

    Side effects:
      - Imports `config.tool_modules` so their @tool decorators register.
      - If `config.static_dir` exists, serves it at `/` with SPA fallback.
    """
    load_modules(config.tool_modules)

    app = FastAPI(title=config.title, version=config.version)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.state.vibekit_config = config

    _register_workspace_routes(app, config)
    _register_static(app, config)
    return app


def _safe_workspace(workspace_id: str) -> Workspace:
    try:
        return get_workspace(workspace_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="workspace not found")


def _workspace_payload(workspace: Workspace) -> dict[str, Any]:
    state = workspace.load_state()
    return {
        "id": workspace.id,
        "name": workspace.name,
        "created_at": state.get("created_at"),
        "updated_at": state.get("updated_at"),
        "items": state.get("items", []),
        "messages": _serialize_messages(state.get("messages", [])),
        "model": state.get("model"),
        "extra": {
            k: v
            for k, v in state.items()
            if k
            not in {
                "id",
                "name",
                "created_at",
                "updated_at",
                "items",
                "messages",
                "model",
            }
        },
    }


def _effective_default_model(config: AppConfig) -> str:
    """The model used when a workspace has no override."""
    return config.model or _DEFAULT_MODEL


def _serialize_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for m in messages:
        content = m.get("content")
        if isinstance(content, str):
            out.append({"role": m["role"], "content": content})
        elif isinstance(content, list):
            out.append({"role": m["role"], "content": content})
    return out


def _register_workspace_routes(app: FastAPI, config: AppConfig) -> None:
    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/config")
    def app_config() -> dict[str, Any]:
        """Lightweight config the frontend can read."""
        return {
            "title": config.title,
            "version": config.version,
            "model": _effective_default_model(config),
            "allow_model_override": config.allow_model_override,
        }

    @app.post("/api/workspaces")
    def api_create_workspace(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        name = None
        if payload and isinstance(payload, dict):
            name = payload.get("name")
        ws = create_workspace(name)
        return _workspace_payload(ws)

    @app.get("/api/workspaces")
    def api_list_workspaces() -> dict[str, Any]:
        return {"workspaces": list_workspaces()}

    @app.get("/api/workspaces/{workspace_id}")
    def api_get_workspace(workspace_id: str) -> dict[str, Any]:
        return _workspace_payload(_safe_workspace(workspace_id))

    @app.patch("/api/workspaces/{workspace_id}")
    def api_patch_workspace(
        workspace_id: str, payload: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Update mutable workspace fields. Currently supports `model`
        (string to override, null to clear) and `name`."""
        ws = _safe_workspace(workspace_id)
        payload = payload or {}
        state = ws.load_state()
        changed = False

        if "model" in payload:
            if not config.allow_model_override:
                raise HTTPException(
                    status_code=403, detail="model override is disabled for this app"
                )
            new_model = payload.get("model")
            if new_model is None or (isinstance(new_model, str) and not new_model.strip()):
                if "model" in state:
                    del state["model"]
                    changed = True
            elif isinstance(new_model, str):
                state["model"] = new_model.strip()
                changed = True
            else:
                raise HTTPException(status_code=400, detail="model must be a string or null")

        if "name" in payload:
            new_name = payload.get("name")
            if not isinstance(new_name, str) or not new_name.strip():
                raise HTTPException(status_code=400, detail="name must be a non-empty string")
            state["name"] = new_name.strip()
            changed = True

        if changed:
            ws.save_state(state)
            ws = _safe_workspace(workspace_id)
        return _workspace_payload(ws)

    @app.delete("/api/workspaces/{workspace_id}/messages")
    def api_reset_messages(workspace_id: str) -> dict[str, Any]:
        ws = _safe_workspace(workspace_id)
        state = ws.load_state()
        state["messages"] = []
        ws.save_state(state)
        return _workspace_payload(ws)

    @app.post("/api/workspaces/{workspace_id}/files")
    async def api_upload_file(workspace_id: str, file: UploadFile) -> dict[str, Any]:
        ws = _safe_workspace(workspace_id)
        target_dir = ws.dir(config.upload_dir)
        filename = Path(file.filename or "upload.bin").name
        dst = target_dir / filename
        i = 1
        while dst.exists():
            dst = target_dir / f"{Path(filename).stem}-{i}{Path(filename).suffix}"
            i += 1
        with dst.open("wb") as f:
            while chunk := await file.read(1024 * 1024):
                f.write(chunk)

        rel_path = ws.rel(dst)
        result: dict[str, Any] = {"file_path": rel_path}

        if config.on_upload is not None:
            try:
                spec = config.on_upload(ws, dst)
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"upload handler failed: {e}")
            if spec:
                spec.setdefault("file_path", rel_path)
                spec.setdefault("source", "upload")
                spec.setdefault("kind", spec.get("kind") or "file")
                entry = items_module.register_item(
                    ws,
                    kind=spec["kind"],
                    data=spec.get("data"),
                    id=spec.get("id"),
                    file_path=spec["file_path"],
                    metadata=spec.get("metadata"),
                    source=spec["source"],
                )
                result["item"] = entry
        return result

    @app.delete("/api/workspaces/{workspace_id}/files/{path:path}")
    def api_delete_file(workspace_id: str, path: str) -> dict[str, Any]:
        ws = _safe_workspace(workspace_id)
        try:
            abs_path = ws.resolve(path)
        except ValueError:
            raise HTTPException(status_code=400, detail="invalid path")
        deleted = False
        if abs_path.exists() and abs_path.is_file():
            try:
                abs_path.unlink()
                deleted = True
            except OSError as e:
                raise HTTPException(status_code=500, detail=f"could not remove: {e}")
        return {"path": path, "deleted": deleted}

    @app.get("/api/workspaces/{workspace_id}/files/{path:path}")
    def api_get_file(workspace_id: str, path: str):
        ws = _safe_workspace(workspace_id)
        try:
            abs_path = ws.resolve(path)
        except ValueError:
            raise HTTPException(status_code=400, detail="invalid path")
        if not abs_path.exists() or not abs_path.is_file():
            raise HTTPException(status_code=404, detail="file not found")
        media_type, _ = mimetypes.guess_type(str(abs_path))
        return FileResponse(abs_path, media_type=media_type or "application/octet-stream")

    @app.delete("/api/workspaces/{workspace_id}/items/{item_id}")
    def api_delete_item(workspace_id: str, item_id: str) -> dict[str, Any]:
        ws = _safe_workspace(workspace_id)
        entry = items_module.unregister_item(ws, item_id)
        return {"id": item_id, "removed": entry is not None, "item": entry}

    @app.websocket("/ws/workspaces/{workspace_id}/agent")
    async def ws_agent(ws_conn: WebSocket, workspace_id: str) -> None:
        await ws_conn.accept()
        try:
            workspace = get_workspace(workspace_id)
        except FileNotFoundError:
            await ws_conn.send_json({"type": "error", "message": "workspace not found"})
            await ws_conn.close()
            return

        try:
            while True:
                msg = await ws_conn.receive_text()
                try:
                    payload = json.loads(msg)
                except json.JSONDecodeError:
                    await ws_conn.send_json({"type": "error", "message": "invalid json"})
                    continue

                kind = payload.get("type")
                if kind == "prompt":
                    user_text = (payload.get("text") or "").strip()
                    if not user_text:
                        await ws_conn.send_json(
                            {"type": "error", "message": "empty prompt"}
                        )
                        continue
                    state = workspace.load_state()
                    effective_model = (
                        (state.get("model") if config.allow_model_override else None)
                        or config.model
                        or _DEFAULT_MODEL
                    )
                    async for event in agent_module.run_agent_turn(
                        workspace,
                        user_text,
                        system_prompt=config.system_prompt,
                        model=effective_model,
                        max_iterations=config.max_iterations,
                        on_tool_result=config.on_tool_result,
                    ):
                        await ws_conn.send_json(event)
                elif kind == "ping":
                    await ws_conn.send_json({"type": "pong"})
                else:
                    await ws_conn.send_json(
                        {"type": "error", "message": f"unknown message type: {kind}"}
                    )
        except WebSocketDisconnect:
            return
        except Exception as e:
            try:
                await ws_conn.send_json({"type": "error", "message": f"server error: {e}"})
            except Exception:
                pass


def _register_static(app: FastAPI, config: AppConfig) -> None:
    static_dir = config.static_dir
    if static_dir is None or not Path(static_dir).exists():
        @app.get("/")
        def placeholder():
            return JSONResponse(
                {
                    "message": (
                        "Frontend is not built. Run `vibekit build` "
                        "or `cd frontend && npm install && npm run build`."
                    )
                }
            )
        return

    static_dir = Path(static_dir)
    assets_dir = static_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/")
    def index():
        return FileResponse(static_dir / "index.html")

    @app.get("/favicon.ico")
    def favicon():
        fav = static_dir / "favicon.ico"
        if fav.exists():
            return FileResponse(fav)
        raise HTTPException(status_code=404)

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str):
        if full_path.startswith(("api/", "ws/")):
            raise HTTPException(status_code=404)
        return FileResponse(static_dir / "index.html")
