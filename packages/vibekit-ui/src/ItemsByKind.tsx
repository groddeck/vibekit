import { useVibekit } from "./context";
import { Item } from "./types";

type Props = {
  kinds?: string[];
  groupBy?: "kind" | "none";
  emptyHint?: string;
  selectedId?: string | null;
  onSelect?: (item: Item) => void;
  onDelete?: (item: Item) => void;
};

export function ItemsByKind({
  kinds,
  groupBy = "kind",
  emptyHint,
  selectedId,
  onSelect,
  onDelete,
}: Props) {
  const { config, fileUrl, itemsByKind } = useVibekit();
  const items = itemsByKind(kinds);

  if (items.length === 0) {
    return (
      <div className="vk-empty">
        {emptyHint ?? "No items yet."}
      </div>
    );
  }

  const renderers = config.itemRenderers ?? {};
  const groups: Record<string, Item[]> = {};
  if (groupBy === "kind") {
    for (const item of items) {
      const k = item.kind || "other";
      (groups[k] ||= []).push(item);
    }
  } else {
    groups[""] = items;
  }

  return (
    <>
      {Object.entries(groups).map(([kind, group]) => (
        <div className="vk-item-group" key={kind || "_"}>
          {groupBy === "kind" && kind && (
            <div className="vk-item-group-header">
              {kind} <span className="vk-count">{group.length}</span>
            </div>
          )}
          <div className="vk-item-grid">
            {group.map((item) => {
              const Renderer = renderers[item.kind] || renderers["*"] || DefaultItemCard;
              return (
                <Renderer
                  key={item.id}
                  item={item}
                  fileUrl={fileUrl}
                  selected={item.id === selectedId}
                  onSelect={onSelect ? () => onSelect(item) : undefined}
                  onDelete={onDelete ? () => onDelete(item) : undefined}
                />
              );
            })}
          </div>
        </div>
      ))}
    </>
  );
}

function DefaultItemCard({
  item,
  selected,
  onSelect,
  onDelete,
}: {
  item: Item;
  fileUrl: (path: string) => string;
  selected?: boolean;
  onSelect?: () => void;
  onDelete?: () => void;
}) {
  const name = item.file_path?.split("/").pop() || item.id;
  return (
    <div
      className={`vk-item-card ${selected ? "selected" : ""}`}
      onClick={onSelect}
      style={{ cursor: onSelect ? "pointer" : "default" }}
      title={item.id}
    >
      {onDelete && (
        <button
          className="vk-item-delete"
          onClick={(e) => {
            e.stopPropagation();
            onDelete();
          }}
          aria-label="Delete item"
        >
          ×
        </button>
      )}
      <div className="vk-item-meta">
        <div className="vk-item-name">{name}</div>
        <div className="vk-item-sub">{item.kind}</div>
      </div>
    </div>
  );
}
