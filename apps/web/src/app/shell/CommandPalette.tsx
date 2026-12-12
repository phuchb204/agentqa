import { useEffect, useMemo, useState } from "react";
import * as DialogPrimitive from "@radix-ui/react-dialog";

import { SearchIcon } from "../../components/Icons";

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

  const grouped = useMemo(() => {
    const map = new Map<string, CommandItem[]>();
    for (const item of filtered) {
      const list = map.get(item.group) ?? [];
      list.push(item);
      map.set(item.group, list);
    }
    return Array.from(map.entries());
  }, [filtered]);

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
        <DialogPrimitive.Overlay className="modal__overlay" />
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
          <DialogPrimitive.Title className="sr-only">Bảng lệnh nhanh</DialogPrimitive.Title>
          <DialogPrimitive.Description className="sr-only">
            Tìm nhanh màn hình hoặc thao tác trong AgentQA.
          </DialogPrimitive.Description>
          <div className="v2-palette__search">
            <SearchIcon size={14} className="muted" />
            <input
              type="search"
              className="v2-palette__input"
              aria-label="Tìm lệnh"
              placeholder="Nhập tên màn hình hoặc lệnh…"
              autoFocus
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
          </div>
          <div className="v2-palette__list" role="listbox" aria-label="Danh sách lệnh">
            {filtered.length === 0 ? (
              <p className="muted" style={{ padding: "12px 10px", margin: 0 }}>
                Không tìm thấy lệnh phù hợp.
              </p>
            ) : (
              grouped.map(([groupName, groupItems]) => (
                <div key={groupName} className="v2-palette__group">
                  <div className="v2-palette__group-title">{groupName}</div>
                  {groupItems.map((item) => {
                    const index = filtered.indexOf(item);
                    return (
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
                        <span>{item.label}</span>
                        {item.shortcut ? <kbd className="v2-kbd">{item.shortcut}</kbd> : null}
                      </button>
                    );
                  })}
                </div>
              ))
            )}
          </div>
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}
