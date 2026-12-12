import * as DialogPrimitive from "@radix-ui/react-dialog";
import type { ReactNode } from "react";

export function Modal({
  open,
  onOpenChange,
  title,
  description,
  children,
  showFooterClose = true,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description?: string;
  children: ReactNode;
  showFooterClose?: boolean;
}) {
  return (
    <DialogPrimitive.Root open={open} onOpenChange={onOpenChange}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay className="modal__overlay" />
        <DialogPrimitive.Content className="modal__content">
          <div className="modal__header">
            <DialogPrimitive.Title className="modal__title">{title}</DialogPrimitive.Title>
            <DialogPrimitive.Close asChild>
              <button type="button" className="btn-ghost" aria-label="Đóng">
                ✕
              </button>
            </DialogPrimitive.Close>
          </div>
          {description ? (
            <DialogPrimitive.Description className="muted">
              {description}
            </DialogPrimitive.Description>
          ) : null}
          {children}
          {showFooterClose ? (
            <div className="row" style={{ justifyContent: "flex-end", marginTop: 12 }}>
              <DialogPrimitive.Close asChild>
                <button type="button">Đóng</button>
              </DialogPrimitive.Close>
            </div>
          ) : null}
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}
