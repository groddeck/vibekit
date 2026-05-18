import {
  ReactNode,
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { Api, createApi } from "./api";
import {
  AgentEvent,
  AppMeta,
  ChatMessage,
  Item,
  ToolCall,
  VibekitConfig,
  WorkspacePayload,
  WorkspaceSummary,
} from "./types";

type Ctx = {
  config: VibekitConfig;
  api: Api;

  /** App-level metadata fetched from /api/config; null until first fetch. */
  appMeta: AppMeta | null;

  workspaces: WorkspaceSummary[];
  workspaceId: string | null;
  workspace: WorkspacePayload | null;
  selectWorkspace: (id: string) => void;
  createWorkspace: (name?: string) => Promise<WorkspacePayload>;
  reloadWorkspace: () => Promise<void>;
  reloadWorkspaces: () => Promise<WorkspaceSummary[]>;
  resetMessages: () => Promise<void>;
  /** Set or clear (null/empty) the per-workspace model override. */
  setWorkspaceModel: (model: string | null) => Promise<void>;

  chat: ChatMessage[];
  liveText: string;
  streaming: boolean;
  tools: ToolCall[];
  sendPrompt: (text: string) => void;

  fileUrl: (path: string) => string;
  itemsByKind: (kind?: string | string[]) => Item[];
};

const VibekitCtx = createContext<Ctx | null>(null);

export function useVibekit(): Ctx {
  const ctx = useContext(VibekitCtx);
  if (!ctx) {
    throw new Error(
      "useVibekit must be used inside <VibeApp>. Wrap your app in <VibeApp config={...}>.",
    );
  }
  return ctx;
}

export function VibekitProvider({
  config,
  children,
}: {
  config: VibekitConfig;
  children: ReactNode;
}) {
  const api = useMemo(
    () => createApi({ base: config.apiBase, wsProtocol: config.wsProtocol }),
    [config.apiBase, config.wsProtocol],
  );

  const [appMeta, setAppMeta] = useState<AppMeta | null>(null);
  const [workspaces, setWorkspaces] = useState<WorkspaceSummary[]>([]);
  const [workspaceId, setWorkspaceId] = useState<string | null>(null);
  const [workspace, setWorkspace] = useState<WorkspacePayload | null>(null);

  const [chat, setChat] = useState<ChatMessage[]>([]);
  const [liveText, setLiveText] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [tools, setTools] = useState<ToolCall[]>([]);

  const wsRef = useRef<WebSocket | null>(null);

  const reloadWorkspaces = useCallback(async () => {
    const { workspaces } = await api.listWorkspaces();
    setWorkspaces(workspaces);
    return workspaces;
  }, [api]);

  const loadWorkspace = useCallback(
    async (id: string) => {
      const p = await api.getWorkspace(id);
      setWorkspace(p);
      setChat(messagesToChat(p.messages));
      setTools([]);
      setLiveText("");
    },
    [api],
  );

  const reloadWorkspace = useCallback(async () => {
    if (!workspaceId) return;
    await loadWorkspace(workspaceId);
  }, [workspaceId, loadWorkspace]);

  const selectWorkspace = useCallback((id: string) => {
    setWorkspaceId(id);
  }, []);

  const createWorkspace = useCallback(
    async (name?: string) => {
      const w = await api.createWorkspace(name);
      await reloadWorkspaces();
      setWorkspaceId(w.id);
      return w;
    },
    [api, reloadWorkspaces],
  );

  const resetMessages = useCallback(async () => {
    if (!workspaceId) return;
    const p = await api.resetMessages(workspaceId);
    setWorkspace(p);
    setChat([]);
    setTools([]);
    setLiveText("");
  }, [api, workspaceId]);

  const setWorkspaceModel = useCallback(
    async (model: string | null) => {
      if (!workspaceId) return;
      const trimmed = typeof model === "string" ? model.trim() : "";
      const p = await api.updateWorkspace(workspaceId, {
        model: trimmed ? trimmed : null,
      });
      setWorkspace(p);
    },
    [api, workspaceId],
  );

  useEffect(() => {
    api.getAppMeta().then(setAppMeta).catch((e) => console.error(e));
  }, [api]);

  useEffect(() => {
    (async () => {
      const existing = await reloadWorkspaces();
      if (existing.length > 0) {
        setWorkspaceId(existing[0].id);
      } else {
        const w = await api.createWorkspace();
        await reloadWorkspaces();
        setWorkspaceId(w.id);
      }
    })().catch((e) => console.error(e));
  }, [api, reloadWorkspaces]);

  useEffect(() => {
    if (!workspaceId) return;
    loadWorkspace(workspaceId).catch(console.error);
  }, [workspaceId, loadWorkspace]);

  const sendPrompt = useCallback(
    (text: string) => {
      if (!text.trim() || !workspaceId || streaming) return;
      setChat((c) => [...c, { role: "user", text }]);
      setLiveText("");
      setStreaming(true);

      const ws = api.openAgentSocket(workspaceId);
      wsRef.current = ws;
      ws.onopen = () => ws.send(JSON.stringify({ type: "prompt", text }));
      ws.onmessage = (ev) => {
        let evt: AgentEvent;
        try {
          evt = JSON.parse(ev.data);
        } catch {
          return;
        }
        if (evt.type === "done") {
          try {
            ws.close();
          } catch {
            // ignore
          }
          return;
        }
        handleAgentEvent(evt, {
          setChat,
          setLiveText,
          setTools,
        });
      };
      ws.onerror = () => setStreaming(false);
      ws.onclose = () => {
        setStreaming(false);
        wsRef.current = null;
        if (workspaceId) loadWorkspace(workspaceId).catch(console.error);
      };
    },
    [api, workspaceId, streaming, loadWorkspace],
  );

  const fileUrl = useCallback(
    (path: string) => (workspaceId ? api.fileUrl(workspaceId, path) : ""),
    [api, workspaceId],
  );

  const itemsByKind = useCallback(
    (kind?: string | string[]): Item[] => {
      const items = workspace?.items || [];
      if (!kind) return items;
      const allowed = Array.isArray(kind) ? new Set(kind) : new Set([kind]);
      return items.filter((i) => allowed.has(i.kind));
    },
    [workspace],
  );

  const value: Ctx = {
    config,
    api,
    appMeta,
    workspaces,
    workspaceId,
    workspace,
    selectWorkspace,
    createWorkspace,
    reloadWorkspace,
    reloadWorkspaces,
    resetMessages,
    setWorkspaceModel,
    chat,
    liveText,
    streaming,
    tools,
    sendPrompt,
    fileUrl,
    itemsByKind,
  };

  return <VibekitCtx.Provider value={value}>{children}</VibekitCtx.Provider>;
}

function handleAgentEvent(
  evt: AgentEvent,
  setters: {
    setChat: (fn: (c: ChatMessage[]) => ChatMessage[]) => void;
    setLiveText: (fn: (t: string) => string) => void;
    setTools: (fn: (t: ToolCall[]) => ToolCall[]) => void;
  },
) {
  if (evt.type === "text_delta") {
    setters.setLiveText((t) => t + evt.delta);
  } else if (evt.type === "assistant_turn") {
    const text = evt.text || "";
    if (text.trim()) {
      setters.setChat((c) => [...c, { role: "assistant", text }]);
    }
    setters.setLiveText(() => "");
  } else if (evt.type === "tool_use") {
    setters.setTools((t) => [
      ...t,
      { id: evt.id, name: evt.name, input: evt.input, status: "running" },
    ]);
  } else if (evt.type === "tool_result") {
    setters.setTools((t) =>
      t.map((c) =>
        c.id === evt.tool_use_id
          ? {
              ...c,
              status: evt.is_error ? "error" : "ok",
              output: evt.output,
              is_error: evt.is_error,
            }
          : c,
      ),
    );
  } else if (evt.type === "error") {
    setters.setChat((c) => [
      ...c,
      { role: "assistant", text: `[error] ${evt.message}` },
    ]);
  }
}

function messagesToChat(messages: any[]): ChatMessage[] {
  const out: ChatMessage[] = [];
  for (const m of messages || []) {
    const role = m.role;
    const content = m.content;
    if (role !== "user" && role !== "assistant") continue;
    if (typeof content === "string") {
      out.push({ role, text: content });
    } else if (Array.isArray(content)) {
      const texts: string[] = [];
      for (const block of content) {
        if (block && block.type === "text" && typeof block.text === "string") {
          texts.push(block.text);
        }
      }
      const joined = texts.join("").trim();
      if (joined) out.push({ role, text: joined });
    }
  }
  return out;
}
