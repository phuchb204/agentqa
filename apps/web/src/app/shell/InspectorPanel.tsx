import * as TabsPrimitive from "@radix-ui/react-tabs";
import { useState } from "react";

export type InspectorTab = "browser" | "context" | "evidence";

export function InspectorPanel({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [tab, setTab] = useState<InspectorTab>("browser");

  if (!open) {
    return null;
  }

  return (
    <aside
      className="v2-inspector"
      data-testid="inspector-panel"
      aria-label="Bảng kiểm tra bên phải"
    >
      <div className="v2-inspector__header">
        <span className="v2-inspector__title">Inspector</span>
        <button type="button" data-variant="ghost" aria-label="Đóng Inspector" onClick={onClose}>
          ×
        </button>
      </div>
      <TabsPrimitive.Root
        className="v2-inspector__tabs"
        value={tab}
        onValueChange={(value) => setTab(value as InspectorTab)}
      >
        <TabsPrimitive.List className="v2-inspector__tablist" aria-label="Tab Inspector">
          <TabsPrimitive.Trigger className="v2-inspector__tab" value="browser">
            Live Browser
          </TabsPrimitive.Trigger>
          <TabsPrimitive.Trigger className="v2-inspector__tab" value="context">
            Context & Skills
          </TabsPrimitive.Trigger>
          <TabsPrimitive.Trigger className="v2-inspector__tab" value="evidence">
            Evidence / Diff
          </TabsPrimitive.Trigger>
        </TabsPrimitive.List>

        <TabsPrimitive.Content className="v2-inspector__body" value="browser">
          <div className="v2-inspector__card" data-testid="inspector-tab-browser">
            <strong>Live Browser Viewport</strong>
            <p className="muted" style={{ margin: 0 }}>
              Khung xem trình duyệt CDP Screencast, Action Overlay và Human Takeover sẽ kết nối trực
              tiếp khi có lượt chạy đang hoạt động.
            </p>
          </div>
        </TabsPrimitive.Content>

        <TabsPrimitive.Content className="v2-inspector__body" value="context">
          <div className="v2-inspector__card" data-testid="inspector-tab-context">
            <strong>Context & Skills</strong>
            <p className="muted" style={{ margin: 0 }}>
              Hiển thị Workspace Instructions, tài nguyên đã ghim (@case, @req, @run) và các QA
              Skills đang nạp theo phiên chat.
            </p>
          </div>
        </TabsPrimitive.Content>

        <TabsPrimitive.Content className="v2-inspector__body" value="evidence">
          <div className="v2-inspector__card" data-testid="inspector-tab-evidence">
            <strong>Evidence / Diff</strong>
            <p className="muted" style={{ margin: 0 }}>
              Xem nhanh diff đề xuất chỉnh sửa ca kiểm thử, ảnh chụp bằng chứng và kết luận độc lập
              từ lớp Verify.
            </p>
          </div>
        </TabsPrimitive.Content>
      </TabsPrimitive.Root>
    </aside>
  );
}
