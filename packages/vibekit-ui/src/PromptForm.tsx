import { useState } from "react";
import { useVibekit } from "./context";

type Props = {
  placeholder?: string;
};

export function PromptForm({ placeholder }: Props) {
  const { sendPrompt, streaming } = useVibekit();
  const [prompt, setPrompt] = useState("");

  const submit = () => {
    const text = prompt.trim();
    if (!text || streaming) return;
    setPrompt("");
    sendPrompt(text);
  };

  return (
    <form
      className="vk-prompt-form"
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <textarea
        placeholder={placeholder ?? "Describe what you want."}
        value={prompt}
        onChange={(e) => setPrompt(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
            e.preventDefault();
            submit();
          }
        }}
        disabled={streaming}
      />
      <button
        type="submit"
        className="vk-primary"
        disabled={streaming || !prompt.trim()}
      >
        {streaming ? "..." : "Send"}
      </button>
    </form>
  );
}
