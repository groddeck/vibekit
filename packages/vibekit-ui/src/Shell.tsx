import {
  CSSProperties,
  ReactNode,
  Children,
  isValidElement,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";
import { useVibekit } from "./context";

const LEFT_WIDTH_DEFAULT = 420;
const LEFT_WIDTH_MIN = 260;
const LEFT_WIDTH_MAX_FRACTION = 0.7;
const LEFT_WIDTH_STORAGE_KEY = "vk-shell-left-width";
const LEFT_WIDTH_STEP = 16;

function readPersistedLeftWidth(): number {
  if (typeof window === "undefined") return LEFT_WIDTH_DEFAULT;
  const raw = window.localStorage?.getItem(LEFT_WIDTH_STORAGE_KEY);
  if (!raw) return LEFT_WIDTH_DEFAULT;
  const n = Number.parseInt(raw, 10);
  return Number.isFinite(n) && n > 0 ? n : LEFT_WIDTH_DEFAULT;
}

function clampLeftWidth(w: number): number {
  const max =
    typeof window !== "undefined"
      ? Math.max(LEFT_WIDTH_MIN, window.innerWidth * LEFT_WIDTH_MAX_FRACTION)
      : 1200;
  return Math.min(Math.max(w, LEFT_WIDTH_MIN), max);
}

type SlotProps = {
  name: string;
  children: ReactNode;
};

/** Marker for content placed inside a region of the Shell. */
export function Slot({ children }: SlotProps): JSX.Element {
  return <>{children}</>;
}
Slot.displayName = "VibekitSlot";

type ShellProps = {
  /** "default": chat+prompt on the left, stacked panels (`right`) on the right.
   *  "single": one column, slots stack vertically. */
  layout?: "default" | "single";
  /** Optional header content (right side), e.g. action buttons. */
  headerActions?: ReactNode;
  /** Hide the workspace switcher in the header. */
  hideWorkspaceSelect?: boolean;
  children: ReactNode;
};

export function Shell({
  layout = "default",
  headerActions,
  hideWorkspaceSelect,
  children,
}: ShellProps) {
  const slots = collectSlots(children);
  const [leftWidth, setLeftWidth] = useState<number>(LEFT_WIDTH_DEFAULT);

  useEffect(() => {
    setLeftWidth(clampLeftWidth(readPersistedLeftWidth()));
  }, []);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const onResize = () => setLeftWidth((w) => clampLeftWidth(w));
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  const persistLeftWidth = useCallback((w: number) => {
    if (typeof window === "undefined") return;
    try {
      window.localStorage?.setItem(LEFT_WIDTH_STORAGE_KEY, String(w));
    } catch {
      /* localStorage unavailable; ignore */
    }
  }, []);

  const style =
    layout === "default"
      ? ({ "--vk-left-w": `${leftWidth}px` } as CSSProperties)
      : undefined;

  return (
    <div className={`vk-app vk-layout-${layout}`} style={style}>
      <Header headerActions={headerActions} hideWorkspaceSelect={hideWorkspaceSelect} />

      {layout === "default" ? (
        <>
          <div className="vk-left">
            {slots.leftMain ?? null}
            {slots.leftBottom ?? null}
          </div>
          <Divider
            value={leftWidth}
            onChange={(w) => setLeftWidth(clampLeftWidth(w))}
            onCommit={(w) => persistLeftWidth(clampLeftWidth(w))}
          />
          <div className="vk-right">
            {(slots.rightTop ||
              slots.rightMid ||
              slots.rightBottom ||
              slots.right) && (
              <>
                {slots.rightTop ?? null}
                {slots.rightMid ?? null}
                {slots.rightBottom ?? null}
                {slots.right ?? null}
              </>
            )}
          </div>
        </>
      ) : (
        <div className="vk-single">
          {slots.leftMain ?? null}
          {slots.rightTop ?? null}
          {slots.rightMid ?? null}
          {slots.rightBottom ?? null}
          {slots.leftBottom ?? null}
          {slots.right ?? null}
        </div>
      )}
    </div>
  );
}

function Divider({
  value,
  onChange,
  onCommit,
}: {
  value: number;
  onChange: (w: number) => void;
  onCommit: (w: number) => void;
}) {
  const ref = useRef<HTMLDivElement | null>(null);
  const dragRef = useRef<{ pointerId: number } | null>(null);

  const onPointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    if (e.button !== 0) return;
    e.preventDefault();
    dragRef.current = { pointerId: e.pointerId };
    ref.current?.setPointerCapture(e.pointerId);
    document.body.classList.add("vk-resizing-cols");
  };

  const onPointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!dragRef.current) return;
    onChange(e.clientX);
  };

  const endDrag = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!dragRef.current) return;
    try {
      ref.current?.releasePointerCapture(dragRef.current.pointerId);
    } catch {
      /* already released */
    }
    dragRef.current = null;
    document.body.classList.remove("vk-resizing-cols");
    onCommit(e.clientX);
  };

  const onKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    let next = value;
    if (e.key === "ArrowLeft") next = value - LEFT_WIDTH_STEP;
    else if (e.key === "ArrowRight") next = value + LEFT_WIDTH_STEP;
    else if (e.key === "Home") next = LEFT_WIDTH_MIN;
    else if (e.key === "End")
      next = clampLeftWidth(Number.MAX_SAFE_INTEGER);
    else return;
    e.preventDefault();
    const clamped = clampLeftWidth(next);
    onChange(clamped);
    onCommit(clamped);
  };

  const onDoubleClick = () => {
    onChange(LEFT_WIDTH_DEFAULT);
    onCommit(LEFT_WIDTH_DEFAULT);
  };

  return (
    <div
      ref={ref}
      className="vk-divider"
      role="separator"
      aria-orientation="vertical"
      aria-label="Resize left panel"
      tabIndex={0}
      onPointerDown={onPointerDown}
      onPointerMove={onPointerMove}
      onPointerUp={endDrag}
      onPointerCancel={endDrag}
      onKeyDown={onKeyDown}
      onDoubleClick={onDoubleClick}
      title="Drag to resize. Double-click to reset."
    />
  );
}

function collectSlots(children: ReactNode): Record<string, ReactNode> {
  const out: Record<string, ReactNode> = {};
  Children.forEach(children, (child) => {
    if (!isValidElement(child)) return;
    const t: any = child.type;
    if (t && (t === Slot || t.displayName === "VibekitSlot")) {
      const name = (child.props as SlotProps).name;
      out[name] = (child.props as SlotProps).children;
    }
  });
  return out;
}

function Header({
  headerActions,
  hideWorkspaceSelect,
}: {
  headerActions?: ReactNode;
  hideWorkspaceSelect?: boolean;
}) {
  const {
    workspaces,
    workspaceId,
    workspace,
    selectWorkspace,
    createWorkspace,
    resetMessages,
    setWorkspaceModel,
    streaming,
    config,
    appMeta,
  } = useVibekit();

  const onNew = async () => {
    const name = window.prompt("Workspace name?", "untitled");
    if (name == null) return;
    await createWorkspace(name || undefined);
  };

  const onReset = async () => {
    if (!workspaceId) return;
    if (!window.confirm("Reset conversation for this workspace?")) return;
    await resetMessages();
  };

  return (
    <div className="vk-header">
      <div className="vk-title">{config.title ?? "vibekit"}</div>
      {!hideWorkspaceSelect && (
        <div className="vk-header-actions">
          {appMeta?.allow_model_override && (
            <ModelInput
              value={workspace?.model ?? ""}
              defaultModel={appMeta.model}
              onCommit={(v) => setWorkspaceModel(v || null)}
              disabled={!workspaceId || streaming}
            />
          )}
          <select
            value={workspaceId || ""}
            onChange={(e) => selectWorkspace(e.target.value)}
          >
            {workspaces.map((w) => (
              <option key={w.id} value={w.id}>
                {w.name} ({w.id.slice(-6)})
              </option>
            ))}
          </select>
          <button onClick={onNew}>New</button>
          <button onClick={onReset} disabled={!workspaceId || streaming}>
            Reset chat
          </button>
          {headerActions}
        </div>
      )}
    </div>
  );
}

function ModelInput({
  value,
  defaultModel,
  onCommit,
  disabled,
}: {
  value: string;
  defaultModel: string;
  onCommit: (v: string) => void | Promise<void>;
  disabled?: boolean;
}) {
  const [draft, setDraft] = useState(value);
  useEffect(() => {
    setDraft(value);
  }, [value]);

  const dirty = draft !== value;
  const overridden = !!(value && value.trim());

  const commit = () => {
    if (!dirty) return;
    onCommit(draft.trim());
  };

  return (
    <label
      className="vk-model-input"
      title={
        overridden
          ? `Workspace override (app default: ${defaultModel})`
          : `Using app default (${defaultModel})`
      }
    >
      <span className="vk-model-label">Model</span>
      <input
        type="text"
        value={draft}
        placeholder={defaultModel}
        spellCheck={false}
        autoCapitalize="off"
        autoCorrect="off"
        disabled={disabled}
        onChange={(e) => setDraft(e.target.value)}
        onBlur={commit}
        onKeyDown={(e) => {
          if (e.key === "Enter") {
            e.preventDefault();
            (e.target as HTMLInputElement).blur();
          } else if (e.key === "Escape") {
            setDraft(value);
            (e.target as HTMLInputElement).blur();
          }
        }}
      />
    </label>
  );
}
