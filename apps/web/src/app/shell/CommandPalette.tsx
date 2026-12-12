import { useEffect, useMemo, useState } from "react";
import * as DialogPrimitive from "@radix-ui/react-dialog";

export interface CommandItem {
  id: string;
  label: string;
  group: string;
  shortcut?: string;
  keywords?: string;
  onSelect: () => void;
}

export function CommandPalette({
  open,
  onOpenChange,
  items,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  items: CommandItem[];
}) {
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);

  const filtered = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    if (!normalized) {
      return items;
    }
    return items.filter((item) => {
      const haystack = `${item.label} ${item.group} ${item.keywords ?? ""}`.toLowerCase();
      return haystack.includes(normalized);
    });
  }, [items, query]);

  useEffect(() => {
    if (open) {
      setQuery("");
      setActiveIndex(0);
    }
  }, [open]);

  useEffect(() => {
    setActiveIndex(0);
  }, [query]);

  function runItem(item: CommandItem) {
    onOpenChange(false);
    item.onSelect();
  }

  return (
    <DialogPrimitive.Root open={open} onOpenChange={onOpenChange}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay className="dialog-overlay" />
        <DialogPrimitive.Content
          className="v2-palette"
          data-testid="command-palette"
          aria-label="Bảng lệnh nhanh"
          onKeyDown={(event) => {
            if (event.key === "ArrowDown") {
              event.preventDefault();
              setActiveIndex((prev) => (filtered.length === 0 ? 0 : (prev + 1) % filtered.length));
            } else if (event.key === "ArrowUp") {
              event.preventDefault();
              setActiveIndex((prev) =>
                filtered.length === 0 ? 0 : (prev - 1 + filtered.length) % filtered.length,
              );
            } else if (event.key === "Enter" && filtered[activeIndex]) {
              event.preventDefault();
              runItem(filtered[activeIndex]);
            }
          }}
        >
          <DialogPrimitive.Title className="skip-link">Bảng lệnh nhanh</DialogPrimitive.Title>
          <DialogPrimitive.Description className="skip-link">
            Tìm nhanh màn hình hoặc thao tác trong AgentQA.
          </DialogPrimitive.Description>
          <input
            type="search"
            className="v2-palette__input"
            aria-label="Tìm lệnh"
            placeholder="Nhập tên màn hình hoặc lệnh…"
            autoFocus
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
          <div className="v2-palette__list" role="listbox" aria-label="Danh sách lệnh">
            {filtered.length === 0 ? (
              <p className="muted" style={{ padding: "8px 10px", margin: 0 }}>
                Không tìm thấy lệnh phù hợp.
              </p>
            ) : (
              filtered.map((item, index) => (
                <button
                  key={item.id}
                  type="button"
                  role="option"
                  aria-selected={index === activeIndex}
                  data-selected={index === activeIndex ? "true" : "false"}
                  className="v2-palette__item"
                  onMouseEnter={() => setActiveIndex(index)}
                  onClick={() => runItem(item)}
                >
                  <span>
                    {item.label} <span className="muted">· {item.group}</span>
                  </span>
                  {item.shortcut ? <kbd className="v2-kbd">{item.shortcut}</kbd> : null}
                </button>
              ))
            )}
          </div>
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}
