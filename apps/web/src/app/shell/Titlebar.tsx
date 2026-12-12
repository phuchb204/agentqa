import { useTheme } from "../theme";

function ThemeControls() {
  const { theme, contrast, setTheme, setContrast } = useTheme();
  return (
    <div className="row" role="group" aria-label="Giao diện" style={{ gap: 4 }}>
      <button
        type="button"
        aria-pressed={theme === "light"}
        onClick={() => setTheme("light")}
        data-variant={theme === "light" ? "primary" : "ghost"}
      >
        Sáng
      </button>
      <button
        type="button"
        aria-pressed={theme === "dark"}
        onClick={() => setTheme("dark")}
        data-variant={theme === "dark" ? "primary" : "ghost"}
      >
        Tối
      </button>
      <label className="row" style={{ gap: 4, fontSize: 12.5, paddingLeft: 4 }}>
        <input
          type="checkbox"
          checked={contrast === "high"}
          onChange={(event) => setContrast(event.target.checked ? "high" : "normal")}
        />
        Tương phản cao
      </label>
    </div>
  );
}

export function Titlebar({
  workspaceName,
  sectionTitle,
  sidebarCollapsed,
  inspectorOpen,
  onToggleSidebar,
  onOpenCommandPalette,
  onToggleInspector,
}: {
  workspaceName: string | undefined;
  sectionTitle: string;
  sidebarCollapsed: boolean;
  inspectorOpen: boolean;
  onToggleSidebar: () => void;
  onOpenCommandPalette: () => void;
  onToggleInspector: () => void;
}) {
  return (
    <header className="v2-titlebar" data-testid="v2-titlebar">
      <button
        type="button"
        data-variant="ghost"
        aria-label={sidebarCollapsed ? "Mở rộng thanh bên" : "Thu gọn thanh bên"}
        aria-pressed={sidebarCollapsed}
        data-testid="toggle-sidebar"
        onClick={onToggleSidebar}
      >
        ☰
      </button>
      <span className="v2-titlebar__brand">AgentQA</span>
      <span className="v2-titlebar__breadcrumb" data-testid="titlebar-breadcrumb">
        {workspaceName ? (
          <>
            <span>/</span>
            <span>{workspaceName}</span>
          </>
        ) : null}
        <span>/</span>
        <span>{sectionTitle}</span>
      </span>
      <div className="v2-titlebar__spacer" />
      <button
        type="button"
        className="v2-titlebar__cmd"
        data-testid="open-command-palette"
        aria-label="Mở bảng lệnh"
        onClick={onOpenCommandPalette}
      >
        <span>Tìm lệnh…</span>
        <kbd className="v2-kbd">⌘K</kbd>
      </button>
      <ThemeControls />
      <button
        type="button"
        data-variant={inspectorOpen ? "primary" : "ghost"}
        aria-pressed={inspectorOpen}
        aria-label="Bật tắt bảng kiểm tra bên phải"
        data-testid="toggle-inspector"
        onClick={onToggleInspector}
      >
        Inspector
      </button>
    </header>
  );
}
