import { useEffect, useMemo, useReducer, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearch } from "@tanstack/react-router";

import { useApi } from "../../api/context";
import { EmptyView, ErrorView, LoadingView } from "../../components/States";
import { SelectMenu } from "../../components/SelectMenu";
import { SummaryHeader } from "../../components/SummaryHeader";
import { useWorkspaceRole } from "../../app/use-role";
import { canRunCases } from "../../app/permissions";
import { LiveBrowserViewport } from "../browser/LiveBrowserViewport";
import { initialLiveState, isTerminalStatus, liveReducer } from "./stream";
import { eventSourceFactory, type StreamFactory, type StreamHandlers } from "./stream-factory";
import { verdictLabel } from "./money";

export type { StreamFactory, StreamHandlers };

export function LiveRunPage({
  workspaceId,
  runId,
  streamFactory = eventSourceFactory,
}: {
  workspaceId: string;
  runId: string;
  streamFactory?: StreamFactory;
}) {
  const api = useApi();
  const role = useWorkspaceRole(workspaceId);
  const canControl = canRunCases(role);
  const [state, dispatch] = useReducer(liveReducer, initialLiveState);
  const [controlMessage, setControlMessage] = useState<string | null>(null);

  const stateQuery = useQuery({
    queryKey: ["run-state", workspaceId, runId],
    queryFn: () => api.getRunState(workspaceId, runId),
    refetchInterval: (query) =>
      state.closedStatus !== null || isTerminalStatus(query.state.data?.status) ? false : 3000,
  });

  useEffect(() => {
    if (stateQuery.data) {
      dispatch({ type: "snapshot", state: stateQuery.data, cursor: stateQuery.data.last_run_seq });
    }
  }, [stateQuery.data]);

  const { refetch: refetchState } = stateQuery;
  const cursorRef = useRef(0);
  useEffect(() => {
    cursorRef.current = state.cursor;
  }, [state.cursor]);

  useEffect(() => {
    const dispose = streamFactory.open(
      `/api/v1/workspaces/${workspaceId}/runs/${runId}/events/stream?cursor=${cursorRef.current}`,
      {
        onOpen: () => dispatch({ type: "stream_open" }),
        onError: () => dispatch({ type: "stream_error" }),
        onSnapshot: ({ state: snapshot, cursor }) =>
          dispatch({ type: "snapshot", state: snapshot, cursor }),
        onEvents: (events) => dispatch({ type: "events", events }),
        onClosed: (status) => {
          dispatch({ type: "closed", status });
          void refetchState();
        },
        onCursorExpired: ({ cursor, availableFrom }) =>
          dispatch({ type: "cursor_expired", cursor, availableFrom }),
      },
    );
    return dispose;
  }, [refetchState, runId, streamFactory, workspaceId]);

  const snapshot = state.snapshot;
  const terminal = state.closedStatus !== null || isTerminalStatus(snapshot?.status);
  const verdict = useMemo(
    () => verdictLabel(snapshot?.verdict ?? null, terminal),
    [snapshot, terminal],
  );

  async function control(action: string) {
    if (terminal || !canControl) return;
    setControlMessage(null);
    try {
      await api.requestControl(workspaceId, runId, action);
      setControlMessage(`Đã gửi yêu cầu ${action} (requested)`);
      await stateQuery.refetch();
    } catch (error) {
      setControlMessage(error instanceof Error ? error.message : "Yêu cầu điều khiển thất bại");
    }
  }

  if (stateQuery.isLoading) {
    return <LoadingView label="Đang tải lượt chạy" />;
  }
  if (stateQuery.isError || snapshot === null) {
    return (
      <ErrorView message="Không tải được lượt chạy" onRetry={() => void stateQuery.refetch()} />
    );
  }

  const controls = snapshot.controls;
  const requested = controls.filter((item) => item.effective_at === null);
  const effective = controls.filter((item) => item.effective_at !== null);

  return (
    <div className="stack">
      <section className="panel">
        <SummaryHeader
          title={
            <>
              Lượt chạy <span className="summary-header__id mono">{runId.slice(0, 8)}</span>
            </>
          }
          actions={
            canControl ? (
              <>
                <button type="button" disabled={terminal} onClick={() => void control("pause")}>
                  Tạm dừng
                </button>
                <button type="button" disabled={terminal} onClick={() => void control("resume")}>
                  Tiếp tục
                </button>
                <button
                  type="button"
                  disabled={terminal}
                  data-variant="danger"
                  onClick={() => void control("cancel")}
                >
                  Huỷ
                </button>
              </>
            ) : null
          }
          detail={
            <>
              <span aria-live="polite">
                {terminal
                  ? "Lượt chạy đã kết thúc"
                  : state.connected
                    ? "Đang theo dõi trực tiếp"
                    : state.reconnecting
                      ? "Đang kết nối lại…"
                      : "Chưa kết nối"}
              </span>
              <span style={{ marginInlineStart: 12 }}>
                Đã gửi {requested.length} lệnh, đã thực hiện {effective.length}
              </span>
            </>
          }
        >
          <span className="badge">{snapshot.status}</span>
          <span
            className={`badge${snapshot.verdict === "passed" ? " badge--passed" : snapshot.verdict === "failed" ? " badge--danger" : " badge--provisional"}`}
            role="status"
          >
            {verdict}
          </span>
          {snapshot.reasons.includes("tainted_by_human") ||
          state.events.some((event) => event.type === "human_intervention") ? (
            <span className="badge badge--warning" data-testid="run-human-intervention-badge">
              Có người can thiệp vào lượt chạy
            </span>
          ) : null}
          {state.cursorExpired ? (
            <span className="badge badge--warning">
              Thiếu sự kiện từ {state.cursorExpired.cursor} đến {state.cursorExpired.availableFrom}{" "}
              do hết hạn truy cập
            </span>
          ) : null}
        </SummaryHeader>
        {controlMessage ? <p role="status">{controlMessage}</p> : null}
      </section>

      <div className="live-grid">
        <section className="panel live-grid__viewport">
          <h3 className="panel__title">Khung trình duyệt trực tiếp (ảnh đã che)</h3>
          <LiveBrowserViewport
            workspaceId={workspaceId}
            runId={runId}
            canControl={canControl && !terminal}
            terminal={terminal}
          />
        </section>

        <aside className="stack live-grid__aside">
          <section className="panel">
            <h3 className="panel__title">Timeline theo run_seq</h3>
            {state.events.length === 0 ? (
              <p className="muted" style={{ fontSize: 12.5, margin: 0 }}>
                Chưa có event nào.
              </p>
            ) : (
              <ol className="oc-timeline-list">
                {state.events.map((event) => (
                  <li key={event.event_id}>
                    <button
                      type="button"
                      className="oc-timeline-event"
                      data-variant={
                        state.selectedEventId === event.event_id ? "primary" : undefined
                      }
                      onClick={() => dispatch({ type: "select_event", eventId: event.event_id })}
                    >
                      <span className="oc-timeline-event__seq mono">#{event.run_seq}</span>{" "}
                      <span className="oc-timeline-event__type mono">{event.type}</span>
                    </button>
                  </li>
                ))}
              </ol>
            )}
            {!state.followLatest ? (
              <button
                type="button"
                className="oc-inline-action"
                onClick={() => dispatch({ type: "follow_latest" })}
              >
                Theo dõi trực tiếp (quay lại bước mới nhất)
              </button>
            ) : null}
          </section>

          <section className="panel">
            <h3 className="panel__title">Lượt thực thi</h3>
            <ul className="oc-execution-list">
              {snapshot.executions.map((execution) => (
                <li key={execution.execution_id} className="oc-execution-row">
                  <span className="oc-execution-row__meta">
                    {execution.logical_key ? (
                      <span className="mono">{execution.logical_key}</span>
                    ) : null}
                    <span className="oc-subtle-tag">{execution.status}</span>
                  </span>
                  <span className="muted" style={{ fontSize: 12 }}>
                    {execution.verdict === "passed"
                      ? "Đạt"
                      : execution.verdict === "failed"
                        ? "Không đạt"
                        : (execution.verdict ?? "Chưa có kết quả riêng")}
                  </span>
                </li>
              ))}
            </ul>
            <Link
              to="/w/$workspaceId/runs/$runId"
              params={{ workspaceId, runId }}
              className="oc-action-link"
            >
              Xem chi tiết →
            </Link>
          </section>
        </aside>
      </div>
    </div>
  );
}

export function RunsListPage({ workspaceId }: { workspaceId: string }) {
  const api = useApi();
  const search = useSearch({ strict: false }) as {
    status?: string;
    verdict?: string;
    policy?: string;
  };
  const [cursor, setCursor] = useState<string | null>(null);
  const [status, setStatus] = useState(search.status ?? "");
  const [verdict, setVerdict] = useState(search.verdict ?? "");
  const [policy, setPolicy] = useState(search.policy ?? "");

  const runsQuery = useQuery({
    queryKey: ["runs", workspaceId, status, verdict, policy, cursor],
    queryFn: () =>
      api.listRuns(workspaceId, {
        status: status || undefined,
        verdict: verdict || undefined,
        policy: policy || undefined,
        cursor: cursor ?? undefined,
      }),
  });

  if (runsQuery.isLoading) {
    return <LoadingView label="Đang tải lượt chạy" />;
  }
  if (runsQuery.isError) {
    return (
      <ErrorView message="Không tải được lượt chạy" onRetry={() => void runsQuery.refetch()} />
    );
  }
  const data = runsQuery.data;
  if (!data) {
    return (
      <EmptyView
        title="Chưa có lượt chạy"
        hint="Gửi một lượt chạy từ editor hoặc API để bắt đầu."
      />
    );
  }

  return (
    <div className="stack">
      <section className="panel">
        <h2 className="panel__title">Lượt chạy ({data.total})</h2>
        <div className="oc-form-row">
          <div className="oc-inline-create__field" style={{ flex: "0 1 185px" }}>
            <span className="oc-inline-create__label">Trạng thái</span>
            <SelectMenu
              ariaLabel="Lọc trạng thái"
              value={status}
              placeholder="Tất cả trạng thái"
              options={[
                { value: "", label: "Tất cả trạng thái" },
                { value: "queued", label: "queued" },
                { value: "running", label: "running" },
                { value: "succeeded", label: "succeeded", dotColor: "success" },
                { value: "failed", label: "failed", dotColor: "danger" },
                { value: "inconclusive", label: "inconclusive", dotColor: "warning" },
                { value: "error", label: "error", dotColor: "danger" },
                { value: "cancelled", label: "cancelled" },
              ]}
              onChange={(next) => setStatus(next)}
            />
          </div>
          <div className="oc-inline-create__field" style={{ flex: "0 1 185px" }}>
            <span className="oc-inline-create__label">Verdict</span>
            <SelectMenu
              ariaLabel="Lọc verdict"
              value={verdict}
              placeholder="Tất cả verdict"
              options={[
                { value: "", label: "Tất cả verdict" },
                { value: "passed", label: "passed", dotColor: "success" },
                { value: "failed", label: "failed", dotColor: "danger" },
                { value: "inconclusive", label: "inconclusive", dotColor: "warning" },
              ]}
              onChange={(next) => setVerdict(next)}
            />
          </div>
          <div className="oc-inline-create__field" style={{ flex: "0 1 220px" }}>
            <span className="oc-inline-create__label">Policy</span>
            <SelectMenu
              ariaLabel="Lọc policy"
              value={policy}
              placeholder="Tất cả policy"
              options={[
                { value: "", label: "Tất cả policy" },
                { value: "jev_cascade", label: "jev_cascade" },
                { value: "replay_healing", label: "replay_healing" },
                { value: "replay", label: "replay" },
                { value: "llm", label: "llm" },
                { value: "default", label: "default" },
              ]}
              onChange={(next) => setPolicy(next)}
            />
          </div>
        </div>
      </section>
      {data.items.length === 0 ? (
        <EmptyView
          title="Không có lượt chạy phù hợp"
          hint="Thử bỏ bộ lọc hoặc gửi lượt chạy mới."
        />
      ) : (
        <section className="panel">
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Run</th>
                  <th>Trạng thái</th>
                  <th>Verdict</th>
                  <th>Annotations</th>
                  <th>Policy</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {data.items.map((item) => {
                  const isActive = item.status === "queued" || item.status === "running";
                  const verdictBadgeClass =
                    item.verdict === "passed"
                      ? "badge--passed"
                      : item.verdict === "failed"
                        ? "badge--danger"
                        : item.verdict === "inconclusive"
                          ? "badge--warning"
                          : "";
                  return (
                    <tr key={item.run_id}>
                      <td className="mono">{item.run_id.slice(0, 8)}</td>
                      <td>
                        <span className={`badge ${isActive ? "badge--info" : ""}`}>
                          {item.status}
                        </span>
                      </td>
                      <td>
                        {item.verdict ? (
                          <span className={`badge ${verdictBadgeClass}`}>{item.verdict}</span>
                        ) : (
                          "Chưa có"
                        )}
                      </td>
                      <td>{item.annotations.join(", ") || "Chưa có"}</td>
                      <td className="mono">{item.policy ?? "Chưa có"}</td>
                      <td style={{ textAlign: "right" }}>
                        <div className="oc-table-actions">
                          <Link
                            to="/w/$workspaceId/live/$runId"
                            params={{ workspaceId, runId: item.run_id }}
                            className="oc-table-action"
                          >
                            Trực tiếp
                          </Link>
                          <Link
                            to="/w/$workspaceId/runs/$runId"
                            params={{ workspaceId, runId: item.run_id }}
                            className="oc-table-action"
                          >
                            Chi tiết
                          </Link>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {data.next_cursor ? (
            <button type="button" onClick={() => setCursor(data.next_cursor)}>
              Trang tiếp
            </button>
          ) : null}
          {cursor ? (
            <button type="button" onClick={() => setCursor(null)}>
              Về trang đầu
            </button>
          ) : null}
        </section>
      )}
    </div>
  );
}
