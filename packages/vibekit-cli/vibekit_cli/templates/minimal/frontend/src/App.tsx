import {
  Chat,
  ItemsByKind,
  PromptForm,
  Section,
  Shell,
  Slot,
  ToolCallLog,
  UploadButton,
  VibeApp,
  type VibekitConfig,
} from "@vibekit/ui";
import "@vibekit/ui/styles.css";
import "./styles.css";

const config: VibekitConfig = {
  title: "${title}",
  itemRenderers: {
  },
};

export default function App() {
  return (
    <VibeApp config={config}>
      <Shell>
        <Slot name="leftMain">
          <Section title="Conversation" className="grow">
            <Chat emptyHint="Say hi! Try: 'echo hello world'." />
            <Section title="Tool calls" defaultCollapsed>
              <ToolCallLog />
            </Section>
          </Section>
        </Slot>
        <Slot name="leftBottom">
          <PromptForm placeholder="What should I do?" />
        </Slot>

        <Slot name="rightTop">
          <Section title="Items" className="grow" actions={<UploadButton />}>
            <ItemsByKind emptyHint="Items registered by tools or uploads will show up here." />
          </Section>
        </Slot>
      </Shell>
    </VibeApp>
  );
}
