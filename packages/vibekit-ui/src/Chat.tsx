import { useEffect, useRef } from "react";
import { useVibekit } from "./context";

type Props = {
  emptyHint?: string;
};

export function Chat({ emptyHint }: Props) {
  const { chat, liveText, streaming } = useVibekit();
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const stickRef = useRef(true);

  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    if (stickRef.current) el.scrollTop = el.scrollHeight;
  }, [chat, liveText, streaming]);

  const onScroll = () => {
    const el = scrollRef.current;
    if (!el) return;
    const distance = el.scrollHeight - el.scrollTop - el.clientHeight;
    stickRef.current = distance < 60;
  };

  return (
    <div className="vk-chat-scroll" ref={scrollRef} onScroll={onScroll}>
      {chat.length === 0 && !streaming && emptyHint && (
        <div className="vk-empty">{emptyHint}</div>
      )}
      <div className="vk-chat">
        {chat.map((m, i) => (
          <div key={i} className={`vk-msg ${m.role}`}>
            <div className="vk-role">{m.role}</div>
            {m.text}
          </div>
        ))}
        {streaming && liveText && (
          <div className="vk-msg assistant">
            <div className="vk-role">assistant</div>
            {liveText}
            <span className="vk-spinner" style={{ marginLeft: 6 }} />
          </div>
        )}
        {streaming && !liveText && (
          <div className="vk-msg assistant">
            <div className="vk-role">assistant</div>
            <span className="vk-spinner" /> thinking...
          </div>
        )}
      </div>
    </div>
  );
}
