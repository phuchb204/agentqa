import { describe, expect, it } from "vitest";

import { loadRunPolicy, runPolicyKey, saveRunPolicy } from "./sites";

describe("run policy persistence", () => {
  it("stores policy per workspace and scope", () => {
    window.localStorage.clear();

    expect(loadRunPolicy("workspace-1", "case-1")).toBe("jev_cascade");
    saveRunPolicy("workspace-1", "case-1", "replay");

    expect(window.localStorage.getItem(runPolicyKey("workspace-1", "case-1"))).toBe("replay");
    expect(loadRunPolicy("workspace-1", "case-1")).toBe("replay");
    expect(loadRunPolicy("workspace-1", "case-2")).toBe("jev_cascade");
  });
});
