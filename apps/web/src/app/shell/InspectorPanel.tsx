import * as TabsPrimitive from "@radix-ui/react-tabs";
import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";

import { useApi } from "../../api/context";
import { SelectMenu } from "../../components/SelectMenu";
import { EmbeddedBrowserPane } from "../../features/browser/EmbeddedBrowserPane";
import { LiveBrowserViewport } from "../../features/browser/LiveBrowserViewport";
import { useInspectorState } from "./inspector-context";

export type InspectorTab = "browser" | "context" | "evidence";

export function InspectorPanel({
  open,
  workspaceId: shellWorkspaceId,
  onClose,
  onStartResize,
  onResetWidth,
}: {
  open: boolean;
  workspaceId?: string;
  onClose: () => void;
  onStartResize?: (clientX: number) => void;
  onResetWidth?: () => void;
}) {
  const api = useApi();
  const [tab, setTab] = useState<InspectorTab>("browser");
  const [browserMode, setBrowserMode] = useState<"embedded" | "run">("embedded");
  const [manualRunId, setManualRunId] = useState<string>("");
  const lastAutoRunIdRef = useRef<string | null>(null);
  const { state, insertIntoChat } = useInspectorState();

  useEffect(() => {
    if (state.activeRunId && state.activeRunId !== lastAutoRunIdRef.current) {
      lastAutoRunIdRef.current = state.activeRunId;
      setBrowserMode("run");
    }
  }, [state.activeRunId]);

  const workspaceId = state.workspaceId ?? shellWorkspaceId;
  const runsQuery = useQuery({
    queryKey: ["runs", workspaceId, "inspector-browser"],
    queryFn: () => api.listRuns(workspaceId!, { limit: "10" }),
    enabled: open && Boolean(workspaceId),
  });

  if (!open) {
    return null;
  }

  const runs = runsQuery.data?.items ?? [];
  const effectiveRunId = manualRunId || state.activeRunId || runs[0]?.run_id || null;
  const showRunViewport = browserMode === "run" && Boolean(workspaceId) && Boolean(effectiveRunId);

  function handleInsertCase(descriptor: unknown) {
    const json = JSON.stringify(descriptor, null, 2);
    if (navigator.clipboard?.writeText) {
      void navigator.clipboard.writeText(json);
    }
    insertIntoChat(`\`\`\`json\n${json}\n\`\`\``);
  }

  return (
    <aside
      className="v2-inspector"
      data-testid="inspector-panel"
      aria-label="Bảng kiểm tra bên phải"
    >
      {onStartResize ? (
        <div
          role="separator"
          aria-orientation="vertical"
          aria-label="Thay đổi độ rộng Inspector"
          className="v2-resize-handle v2-resize-handle--left"
          data-testid="inspector-resize-handle"
          onPointerDown={(event) => {
            event.preventDefault();
            onStartResize(event.clientX);
          }}
          onDoubleClick={() => onResetWidth?.()}
        />
      ) : null}

      <TabsPrimitive.Root
        className="v2-inspector__tabs"
        value={tab}
        onValueChange={(value) => setTab(value as InspectorTab)}
      >
        <div className="v2-inspector__topbar">
          <TabsPrimitive.List className="v2-inspector__tablist" aria-label="Tab Inspector">
            <TabsPrimitive.Trigger className="v2-inspector__tab" value="browser">
              Trình duyệt trực tiếp
            </TabsPrimitive.Trigger>
            <TabsPrimitive.Trigger className="v2-inspector__tab" value="context">
              Ngữ cảnh & Skill
            </TabsPrimitive.Trigger>
            <TabsPrimitive.Trigger className="v2-inspector__tab" value="evidence">
              Bằng chứng / Thay đổi
            </TabsPrimitive.Trigger>
          </TabsPrimitive.List>
          <button
            type="button"
            className="v2-icon-btn"
            aria-label="Đóng Inspector"
            onClick={onClose}
          >
            ×
          </button>
        </div>

        <TabsPrimitive.Content
          className="v2-inspector__body v2-inspector__body--flush"
          value="browser"
        >
          <div className="oc-inspector-browser" data-testid="inspector-tab-browser">
            {showRunViewport && workspaceId && effectiveRunId ? (
              <>
                <div className="oc-inspector-browser__subbar">
                  <div className="row" style={{ gap: 6 }}>
                    <button
                      type="button"
                      data-variant="ghost"
                      className="oc-browser-chrome__mini-btn"
                      onClick={() => setBrowserMode("embedded")}
                    >
                      ← Trình duyệt
                    </button>
                    <span className="mono muted" style={{ fontSize: "11.5px" }}>
                      Run {effectiveRunId.slice(0, 8)}
                    </span>
                  </div>
                  <div className="row" style={{ gap: 6 }}>
                    {runs.length > 0 ? (
                      <SelectMenu
                        ariaLabel="Chọn lượt chạy hiển thị"
                        variant="ghost"
                        align="end"
                        value={effectiveRunId}
                        options={runs.map((r) => ({
                          value: r.run_id,
                          label: `${r.run_id.slice(0, 8)} (${r.status})`,
                        }))}
                        onChange={(next) => setManualRunId(next)}
                      />
                    ) : null}
                    <Link
                      to="/w/$workspaceId/live/$runId"
                      params={{ workspaceId, runId: effectiveRunId }}
                      style={{ fontSize: "12px" }}
                    >
                      Mở rộng ↗
                    </Link>
                  </div>
                </div>
                <div className="oc-inspector-browser__viewport">
                  <LiveBrowserViewport
                    workspaceId={workspaceId}
                    runId={effectiveRunId}
                    compact
                    onInsertToChat={(snippet) => insertIntoChat(snippet)}
                    onInsertToCase={handleInsertCase}
                  />
                </div>
              </>
            ) : workspaceId ? (
              <EmbeddedBrowserPane
                workspaceId={workspaceId}
                onInsertToChat={(snippet) => insertIntoChat(snippet)}
                onInsertToCase={handleInsertCase}
                onAttachLiveRun={effectiveRunId ? () => setBrowserMode("run") : undefined}
              />
            ) : (
              <div className="oc-inspector-browser__canvas">
                <p className="muted">Chọn workspace để mở trình duyệt tích hợp.</p>
              </div>
            )}
          </div>
        </TabsPrimitive.Content>

        <TabsPrimitive.Content className="v2-inspector__body" value="context">
          <div className="v2-inspector__card" data-testid="inspector-tab-context">
            <strong>Ngữ cảnh & Skill</strong>
            <div className="stack" style={{ gap: 10, marginTop: 6 }}>
              {state.meter ? (
                <p className="muted" style={{ margin: 0 }}>
                  Ngữ cảnh: <strong>{Math.round(state.meter.usage_pct)}%</strong> (
                  {state.meter.tokens_used.toLocaleString()} /{" "}
                  {state.meter.tokens_limit.toLocaleString()} tokens)
                </p>
              ) : null}
              <div>
                <span className="v2-inspector__section-label">Hướng dẫn workspace</span>
                {state.instructionsMarkdown ? (
                  <pre className="mono oc-card__pre" style={{ marginTop: 4 }}>
                    {state.instructionsMarkdown.slice(0, 300)}
                  </pre>
                ) : (
                  <p className="muted" style={{ margin: "4px 0 0", fontSize: "12.5px" }}>
                    Chưa có Workspace Instructions.
                  </p>
                )}
              </div>
              <div>
                <span className="v2-inspector__section-label">Skills đang nạp</span>
                {state.session?.active_skills && state.session.active_skills.length > 0 ? (
                  <div className="row" style={{ gap: 6, flexWrap: "wrap", marginTop: 4 }}>
                    {state.session.active_skills.map((slug) => (
                      <span key={slug} className="badge mono">
                        @skill:{slug}
                      </span>
                    ))}
                  </div>
                ) : (
                  <p className="muted" style={{ margin: "4px 0 0", fontSize: "12.5px" }}>
                    Chưa có skill nào được nạp.
                  </p>
                )}
              </div>
              <div>
                <span className="v2-inspector__section-label">Tài nguyên đã ghim</span>
                {state.session?.pinned_context && state.session.pinned_context.length > 0 ? (
                  <div className="row" style={{ gap: 6, flexWrap: "wrap", marginTop: 4 }}>
                    {state.session.pinned_context.map((pin) => (
                      <span key={`${pin.kind}:${pin.ref_id}`} className="badge mono">
                        @{pin.kind}:{pin.ref_id}
                      </span>
                    ))}
                  </div>
                ) : (
                  <p className="muted" style={{ margin: "4px 0 0", fontSize: "12.5px" }}>
                    Chưa ghim @case, @req hay @run nào.
                  </p>
                )}
              </div>
            </div>
          </div>
        </TabsPrimitive.Content>

        <TabsPrimitive.Content className="v2-inspector__body" value="evidence">
          <div className="v2-inspector__card" data-testid="inspector-tab-evidence">
            <strong>Bằng chứng / Thay đổi</strong>
            <div className="stack" style={{ gap: 10, marginTop: 6 }}>
              {state.verdictCards.length > 0 ? (
                <div>
                  <span className="v2-inspector__section-label">
                    Kết luận độc lập từ Verify ({state.verdictCards.length})
                  </span>
                  {state.verdictCards.map((v, idx) => (
                    <p key={idx} style={{ margin: "4px 0 0", fontSize: "12.5px" }}>
                      <strong>{String(v.data?.verdict ?? "").toUpperCase()}</strong>: {v.text}
                    </p>
                  ))}
                </div>
              ) : null}
              {state.diffProposals.length > 0 ? (
                <div>
                  <span className="v2-inspector__section-label">
                    Diff proposals ({state.diffProposals.length})
                  </span>
                  {state.diffProposals.map((d, idx) => (
                    <pre key={idx} className="mono oc-card__pre" style={{ marginTop: 4 }}>
                      {String(d.data?.diff ?? d.text ?? "")}
                    </pre>
                  ))}
                </div>
              ) : null}
              {state.verdictCards.length === 0 && state.diffProposals.length === 0 ? (
                <p className="muted" style={{ margin: 0, fontSize: "12.5px" }}>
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
