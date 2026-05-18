import { AppMeta, WorkspacePayload, WorkspaceSummary } from "./types";

async function jsonFetch<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${body}`);
  }
  return res.json();
}

export type Api = {
  getAppMeta(): Promise<AppMeta>;
  createWorkspace(name?: string): Promise<WorkspacePayload>;
  listWorkspaces(): Promise<{ workspaces: WorkspaceSummary[] }>;
  getWorkspace(id: string): Promise<WorkspacePayload>;
  updateWorkspace(
    id: string,
    patch: { model?: string | null; name?: string },
  ): Promise<WorkspacePayload>;
  resetMessages(id: string): Promise<WorkspacePayload>;
  uploadFile(
    id: string,
    file: File,
  ): Promise<{ file_path: string; item?: any }>;
  deleteFile(id: string, path: string): Promise<{ path: string; deleted: boolean }>;
  deleteItem(
    id: string,
    itemId: string,
  ): Promise<{ id: string; removed: boolean; item: any }>;
  fileUrl(workspaceId: string, path: string): string;
  openAgentSocket(workspaceId: string): WebSocket;
};

export function createApi(opts: { base?: string; wsProtocol?: "ws" | "wss" } = {}): Api {
  const base = opts.base ?? "";
  const wsProto =
    opts.wsProtocol ??
    (typeof location !== "undefined" && location.protocol === "https:" ? "wss" : "ws");

  return {
    getAppMeta() {
      return jsonFetch<AppMeta>(`${base}/api/config`);
    },
    createWorkspace(name?: string) {
      return jsonFetch<WorkspacePayload>(`${base}/api/workspaces`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name }),
      });
    },
    listWorkspaces() {
      return jsonFetch<{ workspaces: WorkspaceSummary[] }>(`${base}/api/workspaces`);
    },
    getWorkspace(id: string) {
      return jsonFetch<WorkspacePayload>(`${base}/api/workspaces/${id}`);
    },
    updateWorkspace(id, patch) {
      return jsonFetch<WorkspacePayload>(`${base}/api/workspaces/${id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(patch),
      });
    },
    resetMessages(id: string) {
      return jsonFetch<WorkspacePayload>(`${base}/api/workspaces/${id}/messages`, {
        method: "DELETE",
      });
    },
    uploadFile(id: string, file: File) {
      const form = new FormData();
      form.append("file", file);
      return jsonFetch<{ file_path: string; item?: any }>(
        `${base}/api/workspaces/${id}/files`,
        { method: "POST", body: form },
      );
    },
    deleteFile(id: string, path: string) {
      return jsonFetch<{ path: string; deleted: boolean }>(
        `${base}/api/workspaces/${id}/files/${path}`,
        { method: "DELETE" },
      );
    },
    deleteItem(id: string, itemId: string) {
      return jsonFetch<{ id: string; removed: boolean; item: any }>(
        `${base}/api/workspaces/${id}/items/${itemId}`,
        { method: "DELETE" },
      );
    },
    fileUrl(workspaceId: string, path: string) {
      return `${base}/api/workspaces/${workspaceId}/files/${path}`;
    },
    openAgentSocket(workspaceId: string): WebSocket {
      const host = typeof location !== "undefined" ? location.host : "";
      return new WebSocket(`${wsProto}://${host}${base}/ws/workspaces/${workspaceId}/agent`);
    },
  };
}
