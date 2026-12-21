import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useApi } from "../../api/context";
import { useWorkspaceRole } from "../../app/use-role";
import { canPromoteCases } from "../../app/permissions";
import { loadSites, chooseSite, siteKey, surveyKey } from "./sites";

export function SiteSetup({ workspaceId: w }: { workspaceId: string }) {
  const api = useApi();
  const canEdit = canPromoteCases(useWorkspaceRole(w));
  const [slug, setSlug] = useState("");
  const [app, setApp] = useState("");
  const [url, setUrl] = useState("");
  const [profile, setProfile] = useState("local");
  const [credential, setCredential] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [choice, setChoice] = useState("");
  const sites = useQuery({ queryKey: ["sites", w], queryFn: () => loadSites(api, w) });
  const refs = useQuery({
    queryKey: ["site-credentials", w],
    queryFn: () => api.listCredentialReferences(w),
    enabled: canEdit,
    retry: false,
  });
  const options = sites.data?.options ?? [];
  const selected = chooseSite(options, w, choice);
  const jobId = selected ? localStorage.getItem(surveyKey(w, selected)) : null;
  const survey = useQuery({
    queryKey: ["survey", w, jobId],
    queryFn: () => api.siteObservation(w, jobId ?? ""),
    enabled: !!jobId,
    retry: false,
  });
  function select(id: string) {
    setChoice(id);
    localStorage.setItem(siteKey(w), id);
    setMessage("");
  }
  async function perform(explore: boolean) {
    if (busy) return;
    setBusy(true);
    setMessage("");
    try {
      if (explore) {
        const result = await api.exploreSite(w, selected);
        localStorage.setItem(surveyKey(w, selected), result.job_id);
        setMessage(
          "Đã đọc " +
            result.pages.length +
            " trang. Có " +
            result.coverage_gaps.length +
            " đường dẫn chưa khảo sát.",
        );
      } else {
        const target = new URL(url.trim());
        if (
          !["http:", "https:"].includes(target.protocol) ||
          target.username ||
          target.password ||
          target.search ||
          target.hash
        )
          throw new Error("Chỉ dùng địa chỉ HTTP(S) công khai, không kèm tài khoản hoặc tham số.");
        const id = app || (await api.createApplication(w, slug.trim())).id;
        setApp(id);
        const saved = await api.addEnvironment(w, id, {
          schema_version: "environment/1",
          base_url: target.href,
          network_profile: profile,
          auth_profile: credential || null,
          allow_write_actions: false,
        });
        select(saved.revision_id);
        setMessage("Đã chọn môi trường vừa lưu.");
        setUrl("");
        setSlug("");
        setCredential("");
      }
    } catch (e) {
      setMessage(
        e instanceof Error
          ? e.message
          : "Không thực hiện được. Kiểm tra lại địa chỉ và quyền truy cập.",
      );
    } finally {
      await sites.refetch();
      setBusy(false);
    }
  }
  return (
    <section className="panel stack">
      <h3 className="panel__title">Website kiểm thử</h3>
      <div className="oc-form-row site-environment-row">
        <label className="stack">
          Môi trường dùng cho ca và bộ ca
          <select
            aria-label="Môi trường đang chọn"
            disabled={busy}
            value={selected}
            onChange={(e) => select(e.target.value)}
          >
            <option value="" disabled>
              Chọn website và phiên bản
            </option>
            {options.map((o) => (
              <option key={o.id} value={o.id}>
                {o.label}
              </option>
            ))}
          </select>
        </label>
        {canEdit ? (
          <button type="button" disabled={!selected || busy} onClick={() => void perform(true)}>
            Khảo sát website
          </button>
        ) : null}
      </div>
      <small className="muted">
        Khảo sát tối đa 5 trang công khai cùng nguồn, không gửi biểu mẫu. Máy chạy cần cho phép địa
        chỉ này.
      </small>
      {sites.isError ? (
        <p role="alert">
          Không tải được môi trường. <button onClick={() => void sites.refetch()}>Thử lại</button>
        </p>
      ) : null}
      {busy || message ? <span role="status">{busy ? "Đang xử lý…" : message}</span> : null}
      {survey.data?.environment_revision_id === selected
        ? survey.data.pages.map((page) => (
            <div key={page.url} className="row" style={{ flexWrap: "wrap" }}>
              <strong>{page.title || page.url}</strong>
              {page.controls.map((c, i) => (
                <span key={i} className="badge">
                  {c.name || c.role}
                </span>
              ))}
            </div>
          ))
        : null}
      {canEdit ? (
        <details open={options.length === 0}>
          <summary style={{ cursor: "pointer" }}>Thêm website hoặc môi trường</summary>
          <div className="stack" style={{ marginTop: 12 }}>
            <div className="row" style={{ flexWrap: "wrap" }}>
              <label className="stack">
                Ứng dụng
                <select value={app} onChange={(e) => setApp(e.target.value)}>
                  <option value="">Website mới</option>
                  {sites.data?.applications.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.logical_key}
                    </option>
                  ))}
                </select>
              </label>
              {!app ? (
                <label className="stack">
                  Mã website
                  <input
                    placeholder="vi_du_shop"
                    value={slug}
                    onChange={(e) => setSlug(e.target.value)}
                  />
                </label>
              ) : null}
              <label className="stack" style={{ flex: 1 }}>
                URL bắt đầu
                <input
                  type="url"
                  placeholder="https://shop.example.com/"
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                />
              </label>
              <label className="stack">
                Loại môi trường
                <select value={profile} onChange={(e) => setProfile(e.target.value)}>
                  <option value="local">Local</option>
                  <option value="dev">Dev</option>
                  <option value="staging">Staging</option>
                </select>
              </label>
              <label className="stack">
                Tài khoản tham chiếu
                <select value={credential} onChange={(e) => setCredential(e.target.value)}>
                  <option value="">Không chọn</option>
                  {refs.data
                    ?.filter((r) => r.status === "active")
                    .map((r) => (
                      <option key={r.credential_ref} value={r.credential_ref}>
                        {r.credential_ref}
                      </option>
                    ))}
                </select>
              </label>
            </div>
            <small className="muted">
              Mỗi lần lưu tạo một phiên bản. Chọn tài khoản chỉ lưu mã tham chiếu. Ca cần có bước
              đăng nhập riêng.
            </small>
            <button
              type="button"
              data-variant="primary"
              disabled={busy || (!app && !slug.trim()) || !url.trim()}
              onClick={() => void perform(false)}
            >
              Lưu môi trường
            </button>
          </div>
        </details>
      ) : null}
    </section>
  );
}
