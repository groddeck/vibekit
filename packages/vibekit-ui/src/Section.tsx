import { ReactNode, useState } from "react";

type Props = {
  title: string;
  className?: string;
  defaultCollapsed?: boolean;
  collapsible?: boolean;
  actions?: ReactNode;
  children: ReactNode;
};

export function Section({
  title,
  className = "",
  defaultCollapsed = false,
  collapsible = true,
  actions,
  children,
}: Props) {
  const [collapsed, setCollapsed] = useState(defaultCollapsed);
  const isCollapsed = collapsible && collapsed;
  return (
    <div className={`vk-section ${className} ${isCollapsed ? "collapsed" : ""}`}>
      <h3>
        {collapsible ? (
          <button
            className="vk-collapse-toggle"
            onClick={() => setCollapsed((c) => !c)}
            title={collapsed ? "Expand" : "Collapse"}
            aria-label={collapsed ? "Expand section" : "Collapse section"}
          >
            {collapsed ? "\u25b8" : "\u25be"} {title}
          </button>
        ) : (
          <span>{title}</span>
        )}
        {actions && !isCollapsed && (
          <span className="vk-section-actions">{actions}</span>
        )}
      </h3>
      {!isCollapsed && <div className="vk-section-body">{children}</div>}
    </div>
  );
}
