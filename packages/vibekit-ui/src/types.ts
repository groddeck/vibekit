export type Item = {
  id: string;
  kind: string;
  data?: Record<string, any>;
  file_path?: string | null;
  metadata?: Record<string, any>;
  source?: string;
  created_at?: number;
};

export type WorkspaceSummary = {
  id: string;
  name: string;
  updated_at?: number;
  item_count?: number;
};

export type WorkspacePayload = {
  id: string;
  name: string;
  created_at: number;
  updated_at: number;
  items: Item[];
  messages: any[];
  /** Workspace-level model override; null/undefined means "use the app default". */
  model?: string | null;
  extra?: Record<string, any>;
};

export type AppMeta = {
  title: string;
  version: string;
  /** Effective default model when a workspace has no override. */
  model: string;
  /** When false, the UI should hide the per-workspace model input. */
  allow_model_override: boolean;
};

export type AgentEvent =
  | { type: "text_delta"; delta: string }
  | { type: "assistant_turn"; text: string; stop_reason: string }
  | { type: "tool_use"; id: string; name: string; input: any }
  | {
      type: "tool_result";
      tool_use_id: string;
      name: string;
      output: any;
      is_error: boolean;
    }
  | { type: "done" }
  | { type: "error"; message: string }
  | { type: "pong" };

export type ToolCall = {
  id: string;
  name: string;
  input: any;
  status: "running" | "ok" | "error";
  output?: any;
  is_error?: boolean;
};

export type ChatMessage = {
  role: "user" | "assistant";
  text: string;
};

export type ItemRenderer = (props: {
  item: Item;
  fileUrl: (path: string) => string;
  selected?: boolean;
  onSelect?: () => void;
  onDelete?: () => void;
}) => any;

export type VibekitConfig = {
  /** App title shown in the header. */
  title?: string;
  /** Per-kind item renderers. ItemsByKind uses these. */
  itemRenderers?: Record<string, ItemRenderer>;
  /** API base path (defaults to ""). */
  apiBase?: string;
  /** WebSocket protocol override. Defaults to ws/wss based on location. */
  wsProtocol?: "ws" | "wss";
};
