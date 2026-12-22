import type { RunCost } from "../../api/types";

import { formatCost } from "./money";

const labels: Record<string, string> = {
  provider_report: "Phí API báo",
  price_estimate: "Giá trị theo bảng giá",
  subscription_allocation: "Phí thuê bao phân bổ",
};

type CostSummary = {
  cost_breakdown?: RunCost[];
  cost_state: string;
  cost_total: string | null;
  cost_currency: string | null;
};

export function RunCosts({ usage }: { usage: CostSummary }) {
  if (!usage.cost_breakdown?.length) {
    return <strong>{formatCost(usage.cost_state, usage.cost_total, usage.cost_currency)}</strong>;
  }
  return (
    <>
      {usage.cost_breakdown.map((item) => (
        <div key={item.basis + item.currency}>
          {labels[item.basis] ?? item.basis}{" "}
          <strong>
            {item.total} {item.currency}
          </strong>
          {item.state === "partial" && " (một phần)"}
        </div>
      ))}
    </>
  );
}
