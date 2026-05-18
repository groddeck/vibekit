import { useState } from "react";
import { useVibekit } from "./context";
import { ToolCall } from "./types";

type Props = {
  emptyHint?: string;
};

export function ToolCallLog({ emptyHint }: Props) {
  const { tools } = useVibekit();
  if (tools.length === 0) {
    return <div className="vk-empty">{emptyHint ?? "No tool calls yet."}</div>;
  }
  return (
    <div className="vk-tool-log">
      {tools.map((c) => (
        <Entry key={c.id} call={c} />
      ))}
    </div>
  );
}

function Entry({ call }: { call: ToolCall }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="vk-entry">
      <div className="vk-head" onClick={() => setOpen((o) => !o)}>
        <div>
          <span className="vk-name">{call.name}</span>
          <span className="vk-input-preview">{oneLineInput(call.input)}</span>
        </div>
        <span className={`vk-status ${call.status}`}>
          {call.status === "running" ? <span className="vk-spinner" /> : call.status}
        </span>
      </div>
      {open && (
        <div className="vk-body">
          <div>
            <div className="vk-label">INPUT</div>
            <pre>{JSON.stringify(call.input, null, 2)}</pre>
          </div>
          {call.output !== undefined && (
            <div>
              <div className="vk-label">OUTPUT</div>
              <pre>{JSON.stringify(call.output, null, 2)}</pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function oneLineInput(input: any): string {
  try {
    const s = JSON.stringify(input);
    return s.length > 80 ? s.slice(0, 77) + "..." : s;
  } catch {
    return "";
  }
}
