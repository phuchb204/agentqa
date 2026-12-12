import { useState, type FormEvent } from "react";

import { ApiClientError, type ApiClient } from "../../api/client";
import type { SessionInfo } from "../../api/types";

export function LoginView({
  api,
  onSuccess,
}: {
  api: ApiClient;
  onSuccess: (result: { csrfToken: string; user: SessionInfo }) => void;
}) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const result = await api.login(username, password);
      onSuccess(result);
    } catch (caught) {
      setError(caught instanceof ApiClientError ? caught.message : "Đăng nhập thất bại");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="v2-login-shell">
      <main className="panel v2-login-card">
        <div className="stack">
          <h1 className="panel__title">Đăng nhập AgentQA</h1>
          <p className="muted">Sử dụng tài khoản workspace của bạn để tiếp tục.</p>
        </div>
        <form className="stack" onSubmit={(event) => void submit(event)}>
          <label className="stack">
            Tài khoản
            <input
              name="username"
              autoComplete="username"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              required
            />
          </label>
          <label className="stack">
            Mật khẩu
            <input
              name="password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
          </label>
          {error ? (
            <p role="alert" className="text-danger">
              {error}
            </p>
          ) : null}
          <button type="submit" className="btn-primary" data-variant="primary" disabled={busy}>
            {busy ? "Đang đăng nhập…" : "Đăng nhập"}
          </button>
        </form>
      </main>
    </div>
  );
}
