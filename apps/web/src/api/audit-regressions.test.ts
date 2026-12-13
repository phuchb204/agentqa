import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { createApiClient } from "./client";

const OriginalRequest = globalThis.Request;
beforeEach(() => {
  vi.stubGlobal(
    "Request",
    class extends OriginalRequest {
      constructor(input: RequestInfo | URL, init?: RequestInit) {
        super(typeof input === "string" ? new URL(input, "http://localhost").href : input, init);
      }
    },
  );
});
afterEach(() => vi.unstubAllGlobals());

it("draft tùy chọn gửi query và nhận 204 không lỗi", async () => {
  const fetch = vi.fn<(request: Request) => Promise<Response>>(
    async () => new Response(null, { status: 204 }),
  );
  vi.stubGlobal("fetch", fetch);
  const client = createApiClient();
  expect(await client.getDraft("w1", "c1")).toBeNull();
  const request = fetch.mock.calls[0]?.[0] as unknown as Request;
  expect(request.url).toContain("optional=true");
});

it("auth mode đọc capability công khai", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => Response.json({ local_auto_login: false })),
  );
  expect(await createApiClient().authMode?.()).toEqual({ local_auto_login: false });
});
