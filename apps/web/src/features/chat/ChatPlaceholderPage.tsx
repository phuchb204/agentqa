import { Link } from "@tanstack/react-router";

export function ChatPlaceholderPage({ workspaceId }: { workspaceId: string }) {
  return (
    <section className="v2-chat-welcome" data-testid="chat-placeholder">
      <div className="v2-chat-welcome__hero">
        <span className="badge badge--info" style={{ alignSelf: "flex-start" }}>
          Workspace v2 · Sẵn sàng cho Wave 10C
        </span>
        <h1 className="page-header__title">Trợ lý kiểm thử AgentQA</h1>
        <p className="page-header__subtitle">
          Không gian hội thoại trung tâm đang sẵn sàng cho nền tảng Agent Runtime (Tools, Skills,
          Context & Live Browser). Bạn có thể cấu hình Provider hoặc mở ngay các quy trình QA bên
          dưới.
        </p>
      </div>
      <div className="v2-chat-welcome__actions">
        <Link
          to="/w/$workspaceId/settings/$section"
          params={{ workspaceId, section: "providers" }}
          className="v2-chat-welcome__card"
        >
          <strong>Kết nối Provider & BYOK</strong>
          <span className="muted">
            Thiết lập khóa API cho LLM và Decision model, kiểm tra kết nối và chọn model mặc định.
          </span>
        </Link>
        <Link to="/w/$workspaceId/cases" params={{ workspaceId }} className="v2-chat-welcome__card">
          <strong>Mở trình soạn thảo YAML</strong>
          <span className="muted">
            Chỉnh sửa cấu trúc kịch bản, promote revision và kiểm tra nhanh trên trình duyệt.
          </span>
        </Link>
        <Link
          to="/w/$workspaceId/overview"
          params={{ workspaceId }}
          className="v2-chat-welcome__card"
        >
          <strong>Bảng tổng hợp workspace</strong>
          <span className="muted">
            Theo dõi nhanh các chỉ số và danh mục tài sản kiểm thử trong không gian làm việc.
          </span>
        </Link>
      </div>
    </section>
  );
}
