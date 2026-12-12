import * as TabsPrimitive from "@radix-ui/react-tabs";
import { Link } from "@tanstack/react-router";
import { useState } from "react";

import { LiveBrowserViewport } from "../../features/browser/LiveBrowserViewport";
import { useInspectorState } from "./inspector-context";

export type InspectorTab = "browser" | "context" | "evidence";

export function InspectorPanel({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [tab, setTab] = useState<InspectorTab>("browser");
  const { state, insertIntoChat } = useInspectorState();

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
            <div
              className="row"
              style={{ justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}
            >
              <strong>Live Browser Viewport</strong>
              {state.workspaceId && state.activeRunId ? (
                <Link
                  to="/w/$workspaceId/live/$runId"
                  params={{ workspaceId: state.workspaceId, runId: state.activeRunId }}
                  style={{ fontSize: "0.76rem" }}
                >
                  Mở trang Live Run
                </Link>
              ) : null}
            </div>
            {state.workspaceId && state.activeRunId ? (
              <LiveBrowserViewport
                workspaceId={state.workspaceId}
                runId={state.activeRunId}
                compact
                onInsertToChat={(snippet) => insertIntoChat(snippet)}
                onInsertToCase={(descriptor) => {
                  const json = JSON.stringify(descriptor, null, 2);
                  if (navigator.clipboard?.writeText) {
                    void navigator.clipboard.writeText(json);
                  }
                  insertIntoChat(`\`\`\`json\n${json}\n\`\`\``);
                }}
              />
            ) : (
              <p className="muted" style={{ margin: 0 }}>
                Khung xem trình duyệt CDP Screencast, Action Overlay và Human Takeover sẽ kết nối
                trực tiếp khi có lượt chạy đang hoạt động.
              </p>
            )}
          </div>
        </TabsPrimitive.Content>

        <TabsPrimitive.Content className="v2-inspector__body" value="context">
          <div className="v2-inspector__card" data-testid="inspector-tab-context">
            <strong>Context & Skills</strong>
            <div className="stack" style={{ gap: 8, marginTop: 8 }}>
              {state.meter ? (
                <p className="muted" style={{ margin: 0 }}>
                  Ngữ cảnh: <strong>{Math.round(state.meter.used_pct)}%</strong> (
                  {state.meter.used_tokens} / {state.meter.context_window} tokens)
                </p>
              ) : null}
              {state.instructionsMarkdown ? (
                <div>
                  <span className="muted" style={{ fontSize: "0.78rem" }}>
                    Workspace Instructions
                  </span>
                  <pre
                    className="mono"
                    style={{ margin: "4px 0 0", whiteSpace: "pre-wrap", fontSize: "0.76rem" }}
                  >
                    {state.instructionsMarkdown.slice(0, 300)}
                  </pre>
                </div>
              ) : (
                <p className="muted" style={{ margin: 0 }}>
                  Chưa có Workspace Instructions.
                </p>
              )}
              <div>
                <span className="muted" style={{ fontSize: "0.78rem" }}>
                  Skills đang nạp
                </span>
                {state.session?.active_skills && state.session.active_skills.length > 0 ? (
                  <div className="row" style={{ gap: 6, flexWrap: "wrap", marginTop: 4 }}>
                    {state.session.active_skills.map((slug) => (
                      <span key={slug} className="mono" style={{ fontSize: "0.78rem" }}>
                        @skill:{slug}
                      </span>
                    ))}
                  </div>
                ) : (
                  <p className="muted" style={{ margin: "4px 0 0" }}>
                    Chưa có skill nào được nạp.
                  </p>
                )}
              </div>
              <div>
                <span className="muted" style={{ fontSize: "0.78rem" }}>
                  Tài nguyên đã ghim
                </span>
                {state.session?.pinned_context && state.session.pinned_context.length > 0 ? (
                  <ul style={{ margin: "4px 0 0", paddingLeft: 16 }}>
                    {state.session.pinned_context.map((pin) => (
                      <li
                        key={`${pin.kind}:${pin.ref}`}
                        className="mono"
                        style={{ fontSize: "0.78rem" }}
                      >
                        @{pin.kind}:{pin.ref}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="muted" style={{ margin: "4px 0 0" }}>
                    Chưa ghim @case, @requirement hay @run nào.
                  </p>
                )}
              </div>
            </div>
          </div>
        </TabsPrimitive.Content>

        <TabsPrimitive.Content className="v2-inspector__body" value="evidence">
          <div className="v2-inspector__card" data-testid="inspector-tab-evidence">
            <strong>Evidence / Diff</strong>
            <div className="stack" style={{ gap: 8, marginTop: 8 }}>
              {state.verdictCards.length > 0 ? (
                <div>
                  <span className="muted" style={{ fontSize: "0.78rem" }}>
                    Kết luận độc lập từ Verify ({state.verdictCards.length})
                  </span>
                  {state.verdictCards.map((v, idx) => (
                    <p key={idx} style={{ margin: "4px 0 0", fontSize: "0.82rem" }}>
                      <strong>{String(v.data?.verdict ?? "").toUpperCase()}</strong>: {v.text}
                    </p>
                  ))}
                </div>
              ) : null}
              {state.diffProposals.length > 0 ? (
                <div>
                  <span className="muted" style={{ fontSize: "0.78rem" }}>
                    Diff proposals ({state.diffProposals.length})
                  </span>
                  {state.diffProposals.map((d, idx) => (
                    <pre
                      key={idx}
                      className="mono"
                      style={{ margin: "4px 0 0", fontSize: "0.74rem", overflowX: "auto" }}
                    >
                      {String(d.data?.diff ?? d.text ?? "")}
                    </pre>
                  ))}
                </div>
              ) : null}
              {state.verdictCards.length === 0 && state.diffProposals.length === 0 ? (
                <p className="muted" style={{ margin: 0 }}>
                  Xem nhanh diff đề xuất chỉnh sửa ca kiểm thử, ảnh chụp bằng chứng và kết luận độc
                  lập từ lớp Verify.
                </p>
              ) : null}
            </div>
          </div>
        </TabsPrimitive.Content>
      </TabsPrimitive.Root>
    </aside>
  );
}
