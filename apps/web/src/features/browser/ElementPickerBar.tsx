import {
  formatDescriptorForChat,
  type PickedElementData,
  type TargetDescriptorData,
} from "./useBrowserStream";

export function ElementPickerBar({
  picked,
  onInsertToChat,
  onInsertToCase,
  onClose,
}: {
  picked: PickedElementData;
  onInsertToChat?: (snippet: string, descriptor: TargetDescriptorData) => void;
  onInsertToCase?: (descriptor: TargetDescriptorData) => void;
  onClose: () => void;
}) {
  const chatSnippet = formatDescriptorForChat(picked.descriptor);

  return (
    <div
      className="stack"
      data-testid="element-picker-bar"
      style={{
        gap: 6,
        padding: "8px 10px",
        borderTop: "1px solid var(--border-subtle, rgba(255,255,255,0.08))",
        background: "var(--bg-layer-02, #242424)",
        fontSize: "0.8rem",
      }}
    >
      <div
        className="row"
        style={{ gap: 8, alignItems: "center", justifyContent: "space-between" }}
      >
        <strong>Phần tử đã chọn: {picked.preview_text}</strong>
        <button
          type="button"
          data-variant="ghost"
          aria-label="Đóng kết quả chọn phần tử"
          onClick={onClose}
        >
          ×
        </button>
      </div>
      <code
        className="mono"
        data-testid="picked-descriptor-preview"
        style={{ fontSize: "0.74rem" }}
      >
        {chatSnippet}
      </code>
      <div className="row" style={{ gap: 6, flexWrap: "wrap" }}>
        {onInsertToChat ? (
          <button
            type="button"
            data-variant="primary"
            data-testid="picker-insert-chat-btn"
            onClick={() => onInsertToChat(chatSnippet, picked.descriptor)}
          >
            Chèn vào Chat
          </button>
        ) : null}
        {onInsertToCase ? (
          <button
            type="button"
            data-testid="picker-insert-case-btn"
            onClick={() => onInsertToCase(picked.descriptor)}
          >
            Chèn vào Case Editor
          </button>
        ) : null}
      </div>
    </div>
  );
}
