import { describe, expect, it } from "vitest";

import type { HealingRecord } from "../../api/types";
import { applyHealingPatch, summarizeDecision, summarizeTarget } from "./healing";

function record(overrides: Partial<HealingRecord> = {}): HealingRecord {
  return {
    record_id: "h1",
    run_id: "run-1",
    execution_id: "exec-1",
    attempt_id: "att-1",
    actor: "action",
    node_id: "delete_item",
    opportunity_id: "opp-1",
    attempt_ref: "heal-1",
    decision: "recovered",
    ranking: null,
    expected_signature: "button|xoá việc",
    actual_signature: "button|xoá",
    original_target: { intent: "delete_item", role: "button", name: "Xoá việc" },
    actual_target: { intent: "delete_item", role: "button", name: "Xoá" },
    dispatch_outcome: "succeeded",
    guard_checks: ["uniqueness", "role"],
    postconditions_ok: true,
    refusal_reason: null,
    error: null,
    proposal: {
      node_id: "delete_item",
      intent: "delete_item",
      proposed: { intent: "delete_item", role: "button", name: "Xoá", locators: [] },
      locator: null,
      source_run_id: "run-1",
    },
    source_run_id: "run-1",
    case_id: "case-1",
    case_revision_id: "rev-1",
    recorded_at: new Date().toISOString(),
    ...overrides,
  };
}

describe("applyHealingPatch", () => {
  it("patches the node target by node id without touching other nodes", () => {
    const content = {
      nodes: [
        { id: "open", kind: "action", target: { intent: "open" } },
        { id: "delete_item", kind: "action", target: { intent: "delete_item", name: "Xoá việc" } },
      ],
    };
    const result = applyHealingPatch(content, record());
    expect(result.applied).toBe(true);
    const nodes = result.content.nodes as Record<string, unknown>[];
    expect((nodes[1].target as Record<string, unknown>).name).toBe("Xoá");
    expect((content.nodes[1].target as Record<string, unknown>).name).toBe("Xoá việc");
  });

  it("patches an assertion target for evidence recovery ids", () => {
    const content = {
      nodes: [
        {
          id: "result",
          kind: "checkpoint",
          assertions: [
            { id: "delete_button_visible", target: { intent: "delete_item", name: "Xoá cũ" } },
          ],
        },
      ],
    };
    const result = applyHealingPatch(
      content,
      record({
        actor: "evidence",
        node_id: "result:delete_button_visible",
        proposal: {
          node_id: "result:delete_button_visible",
          intent: "delete_item",
          proposed: { intent: "delete_item", role: "button", name: "Xoá" },
          locator: { kind: "test_id", value: "delete-a" },
          source_run_id: "run-1",
        },
      }),
    );
    expect(result.applied).toBe(true);
    const nodes = result.content.nodes as Record<string, unknown>[];
    const assertions = nodes[0].assertions as Record<string, unknown>[];
    expect((assertions[0].target as Record<string, unknown>).name).toBe("Xoá");
  });

  it("reports not applied when the node does not exist", () => {
    const result = applyHealingPatch({ nodes: [] }, record());
    expect(result.applied).toBe(false);
  });

  it("reports not applied when there is no proposal", () => {
    const result = applyHealingPatch(
      { nodes: [] },
      record({ proposal: null, decision: "refused" }),
    );
    expect(result.applied).toBe(false);
  });
});

describe("summarizeTarget", () => {
  it("phân biệt hai cách định vị cùng một liên kết", () => {
    const link = { intent: "open_faq", role: "link", name: "FAQ" };
    const original = summarizeTarget({ ...link, locators: [{ kind: "css", value: "#faq-old" }] });
    expect(original.label).toContain("css:#faq-old");
    expect(summarizeTarget(link).label).toBe("open_faq, link, FAQ");
  });

  it("summarizes role/name/scope/locator", () => {
    const summary = summarizeTarget({
      intent: "delete_item",
      role: "button",
      name: "Xoá",
      locators: [{ kind: "test_id", value: "delete-a" }],
      entity_scope: { field: "text", value: { kind: "literal", value: "Việc A" } },
    });
    expect(summary.label).toContain("delete_item");
    expect(summary.locator).toBe("test_id:delete-a");
    expect(summary.entityScope).toBe("Việc A");
  });

  it("handles missing target", () => {
    expect(summarizeTarget(null).label).toBe("Chưa có");
  });
});

describe("summarizeDecision", () => {
  it("shows the rule comparison and the model's own answer only if available", () => {
    expect(summarizeDecision(null)).toBeNull();
    expect(summarizeDecision({ ranker: "heuristic" })).toBeNull();
    expect(summarizeDecision({ decision_evidence: { answer: null } })).toBeNull();
    const summary = summarizeDecision({
      decision_evidence: {
        model: "fake",
        provider: "test",
        rule_outcome: "refuse",
        rule_reason: "ambiguous_margin",
        rule_margin: 0.04,
        criteria: { c1: "FAQ", c2: "Hỏi đáp" },
        answer: { choice: "c1", confidence: 0.82, probabilities: { c2: 0.3, c1: 0.7 } },
      },
    });
    expect(summary?.choice).toBe("FAQ (c1)");
    expect(summary?.model).toBe("fake · test");
    expect(summary?.rule).toContain("0,04 (quá thấp)");
    expect(summary?.confidence).toBe("0,82");
    expect(summary?.margin).toBe("0,4");
  });
});
