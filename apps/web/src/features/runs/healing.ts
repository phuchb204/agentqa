import type { HealingRecord } from "../../api/types";

export function summarizeDecision(ranking: HealingRecord["ranking"]) {
  const evidence = ranking?.decision_evidence as
    | {
        model?: string;
        provider?: string;
        rule_outcome?: string;
        rule_reason?: string;
        rule_margin?: number;
        criteria?: Record<string, string>;
        answer?: { choice: string; confidence: number; probabilities: Record<string, number> };
      }
    | undefined;
  if (!evidence?.answer) return null;
  const { choice, confidence, probabilities } = evidence.answer;
  const scores = Object.values(probabilities).sort((a, b) => b - a);
  const format = (value?: number) =>
    typeof value === "number" ? value.toLocaleString("vi-VN", { maximumFractionDigits: 4 }) : "—";
  const rule = evidence.rule_outcome === "recover" ? "Có đề xuất" : "Không chọn được phần tử";
  return {
    rule: `${rule} · Chênh lệch ${format(evidence.rule_margin)}${evidence.rule_reason === "ambiguous_margin" ? " (quá thấp)" : ""}`,
    model: `${evidence.model ?? "Chưa rõ tên"} · ${evidence.provider ?? "Chưa rõ nhà cung cấp"}`,
    choice: `${evidence.criteria?.[choice] ?? choice} (${choice})`,
    confidence: format(confidence),
    margin: format(scores.length > 1 ? scores[0] - scores[1] : undefined),
  };
}

export interface HealingTargetSummary {
  label: string;
  role: string | null;
  name: string | null;
  locator: string | null;
  entityScope: string | null;
}

export function summarizeTarget(
  target: Record<string, unknown> | null | undefined,
): HealingTargetSummary {
  if (!target) {
    return { label: "Chưa có", role: null, name: null, locator: null, entityScope: null };
  }
  const locators = Array.isArray(target.locators)
    ? (target.locators as { kind?: string; value?: string }[])
    : [];
  const first = locators[0];
  const scope = target.entity_scope as { value?: { value?: unknown } } | undefined;
  const scopeValue = scope?.value?.value;
  return {
    label:
      [target.intent, target.role, target.name, ...locators.map((l) => `${l.kind}:${l.value}`)]
        .filter(Boolean)
        .join(", ") || "Chưa có",
    role: (target.role as string | null) ?? null,
    name: (target.name as string | null) ?? null,
    locator: first ? `${first.kind}:${first.value}` : null,
    entityScope: typeof scopeValue === "string" ? scopeValue : null,
  };
}

function patchTarget(node: Record<string, unknown>, proposed: Record<string, unknown>): boolean {
  const before = JSON.stringify(node.target ?? null);
  node.target = proposed;
  return JSON.stringify(node.target) !== before;
}

function patchNodes(nodes: unknown, record: HealingRecord): boolean {
  if (!Array.isArray(nodes)) {
    return false;
  }
  for (const entry of nodes) {
    if (!entry || typeof entry !== "object") {
      continue;
    }
    const node = entry as Record<string, unknown>;
    if (node.id === record.node_id && record.proposal?.proposed) {
      return patchTarget(node, record.proposal.proposed as Record<string, unknown>);
    }
    if (Array.isArray(node.assertions)) {
      for (const assertion of node.assertions) {
        const item = assertion as Record<string, unknown>;
        if (
          `${String(node.id)}:${String(item.id)}` === record.node_id &&
          record.proposal?.proposed
        ) {
          return patchTarget(item, record.proposal.proposed as Record<string, unknown>);
        }
      }
    }
    if (
      patchNodes(node.then_nodes, record) ||
      patchNodes(node.else_nodes, record) ||
      patchNodes(node.body, record)
    ) {
      return true;
    }
  }
  return false;
}

export function applyHealingPatch(
  content: Record<string, unknown>,
  record: HealingRecord,
): { content: Record<string, unknown>; applied: boolean } {
  if (!record.proposal?.proposed) {
    return { content, applied: false };
  }
  const cloned = JSON.parse(JSON.stringify(content)) as Record<string, unknown>;
  const applied = patchNodes(cloned.nodes, record);
  return { content: cloned, applied };
}
