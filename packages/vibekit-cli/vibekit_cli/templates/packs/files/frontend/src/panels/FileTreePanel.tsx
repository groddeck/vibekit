import { Section, useVibekit } from "@vibekit/ui";

export default function FileTreePanel() {
  const { workspace } = useVibekit();
  const files = (workspace?.items || []).filter((i) => i.kind === "file");
  return (
    <Section title="Files" className="grow">
      {files.length === 0 ? (
        <div className="vk-empty">
          No file items yet. Ask the agent to write some, e.g. "create a notes.md file".
        </div>
      ) : (
        <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
          {files.map((f) => (
            <li key={f.id} style={{ padding: "4px 0", borderBottom: "1px solid var(--vk-border)" }}>
              {f.file_path}
              {f.metadata?.size_bytes ? (
                <span style={{ color: "var(--vk-muted)", marginLeft: 6 }}>
                  ({f.metadata.size_bytes}b)
                </span>
              ) : null}
            </li>
          ))}
        </ul>
      )}
    </Section>
  );
}
