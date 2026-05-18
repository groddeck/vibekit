# @vibekit/ui

React shell for vibekit apps. Provides a `<VibeApp>` provider, a slotted `<Shell>` layout, the built-in `<Chat>`, `<PromptForm>`, `<ToolCallLog>`, `<ItemsByKind>`, `<UploadButton>` components, and a `useVibekit()` hook for headless access to workspace state, the agent socket, and items.

```tsx
import {
  VibeApp,
  Shell,
  Slot,
  Section,
  Chat,
  PromptForm,
  ToolCallLog,
  ItemsByKind,
  UploadButton,
} from "@vibekit/ui";
import "@vibekit/ui/styles.css";

export default function App() {
  return (
    <VibeApp config={{ title: "my-tool", itemRenderers: { /* per-kind renderers */ } }}>
      <Shell>
        <Slot name="leftMain">
          <Section title="Conversation" className="grow">
            <Chat />
            <Section title="Tool calls">
              <ToolCallLog />
            </Section>
          </Section>
          <PromptForm placeholder="What should we do?" />
        </Slot>

        <Slot name="rightMid">
          <Section title="Items" actions={<UploadButton />}>
            <ItemsByKind />
          </Section>
        </Slot>
      </Shell>
    </VibeApp>
  );
}
```

Slot names: `leftMain`, `leftBottom`, `rightTop`, `rightMid`, `rightBottom`, `right` (free-form).

If you want a fully custom layout, use `useVibekit()` directly and skip `<Shell>`.
