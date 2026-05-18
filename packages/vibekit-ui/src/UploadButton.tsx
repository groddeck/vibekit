import { useRef, useState } from "react";
import { useVibekit } from "./context";

type Props = {
  accept?: string;
  multiple?: boolean;
  label?: string;
};

export function UploadButton({ accept, multiple = true, label = "Upload" }: Props) {
  const { workspaceId, api, reloadWorkspace } = useVibekit();
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [busy, setBusy] = useState(false);

  const onFiles = async (files: File[]) => {
    if (!workspaceId || files.length === 0) return;
    setBusy(true);
    try {
      for (const f of files) {
        await api.uploadFile(workspaceId, f);
      }
      await reloadWorkspace();
    } catch (e) {
      window.alert(`Upload failed: ${e instanceof Error ? e.message : e}`);
    } finally {
      setBusy(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  };

  return (
    <>
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        multiple={multiple}
        style={{ display: "none" }}
        onChange={(e) => onFiles(Array.from(e.target.files || []))}
      />
      <button
        onClick={() => inputRef.current?.click()}
        disabled={busy || !workspaceId}
      >
        {busy ? "..." : label}
      </button>
    </>
  );
}
