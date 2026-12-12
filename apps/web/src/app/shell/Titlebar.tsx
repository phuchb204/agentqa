import {
  ContrastIcon,
  MoonIcon,
  PanelRightIcon,
  SearchIcon,
  SidebarToggleIcon,
  SunIcon,
} from "../../components/Icons";
import { useTheme } from "../theme";

function ThemeControls() {
  const { theme, contrast, setTheme, setContrast } = useTheme();
  return (
    <div className="v2-titlebar__theme" role="group" aria-label="Giao diện">
      <button
        type="button"
        className="v2-icon-btn"
        aria-label="Sáng"
        title="Giao diện sáng"
        aria-pressed={theme === "light"}
        data-active={theme === "light" ? "true" : "false"}
        onClick={() => setTheme("light")}
      >
        <SunIcon size={14} />
      </button>
      <button
        type="button"
        className="v2-icon-btn"
        aria-label="Tối"
        title="Giao diện tối"
        aria-pressed={theme === "dark"}
        data-active={theme === "dark" ? "true" : "false"}
        onClick={() => setTheme("dark")}
      >
        <MoonIcon size={14} />
      </button>
      <label
        className="v2-icon-btn v2-contrast-toggle"
        title="Tương phản cao"
        data-active={contrast === "high" ? "true" : "false"}
      >
        <input
          type="checkbox"
          className="sr-only"
          aria-label="Tương phản cao"
          checked={contrast === "high"}
          onChange={(event) => setContrast(event.target.checked ? "high" : "normal")}
        />
        <ContrastIcon size={14} />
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
        className="v2-icon-btn"
        aria-label={sidebarCollapsed ? "Mở rộng thanh bên" : "Thu gọn thanh bên"}
        aria-pressed={sidebarCollapsed}
        data-testid="toggle-sidebar"
        onClick={onToggleSidebar}
      >
        <SidebarToggleIcon size={15} />
      </button>
      <span className="v2-titlebar__brand">AgentQA</span>
      <span className="v2-titlebar__breadcrumb" data-testid="titlebar-breadcrumb">
        {workspaceName ? (
          <>
            <span className="v2-titlebar__sep">/</span>
            <span>{workspaceName}</span>
          </>
        ) : null}
        <span className="v2-titlebar__sep">/</span>
        <span className="v2-titlebar__section">{sectionTitle}</span>
      </span>
      <div className="v2-titlebar__spacer" />
      <button
        type="button"
        className="v2-titlebar__cmd"
        data-testid="open-command-palette"
        aria-label="Mở bảng lệnh"
        onClick={onOpenCommandPalette}
      >
        <SearchIcon size={13} />
        <span className="v2-titlebar__cmd-label">Tìm lệnh…</span>
        <kbd className="v2-kbd">⌘K</kbd>
      </button>
      <ThemeControls />
      <button
        type="button"
        className="v2-icon-btn"
        data-active={inspectorOpen ? "true" : "false"}
        aria-pressed={inspectorOpen}
        aria-label="Bật tắt bảng kiểm tra bên phải"
        title="Inspector"
        data-testid="toggle-inspector"
        onClick={onToggleInspector}
      >
        <PanelRightIcon size={15} />
      </button>
    </header>
  );
}
