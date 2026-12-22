import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { RunCosts } from "./RunCosts";

it("tách phí Go bằng 0 và giá tham chiếu nhỏ, giữ phần chưa đủ dữ liệu", () => {
  render(
    <RunCosts
      usage={{
        cost_state: "complete",
        cost_total: "0",
        cost_currency: "USD",
        cost_breakdown: [
          { basis: "provider_report", total: "0", currency: "USD", state: "complete" },
          { basis: "price_estimate", total: "0.00011937", currency: "USD", state: "partial" },
        ],
      }}
    />,
  );
  expect(screen.getByText("0 USD").parentElement?.textContent).toContain("Phí API báo");
  expect(screen.getByText("0.00011937 USD").parentElement?.textContent).toContain(
    "Giá trị theo bảng giá 0.00011937 USD (một phần)",
  );
});
