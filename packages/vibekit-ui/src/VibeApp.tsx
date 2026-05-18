import { ReactNode } from "react";
import { VibekitProvider } from "./context";
import { VibekitConfig } from "./types";

type Props = {
  config: VibekitConfig;
  children: ReactNode;
};

/** Top-level provider. Wrap your app once. */
export function VibeApp({ config, children }: Props) {
  return <VibekitProvider config={config}>{children}</VibekitProvider>;
}
