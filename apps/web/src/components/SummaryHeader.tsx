import type { ReactNode } from "react";

export function SummaryHeader({
  title,
  actions,
  children,
  detail,
}: {
  title: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
  detail?: ReactNode;
}) {
  return (
    <header className="summary-header">
      <div className="summary-header__lead">
        <h2 className="page-header__title">{title}</h2>
        {actions ? <div className="summary-header__actions row">{actions}</div> : null}
      </div>
      <div className="summary-header__tags row">{children}</div>
      {detail ? <p className="summary-header__detail muted">{detail}</p> : null}
    </header>
  );
}
