import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, createResearch, exportUrl, getSession } from "@/lib/api";

function mockFetch(status: number, body: unknown) {
  return vi.fn().mockResolvedValue({
    ok: status >= 200 && status < 300,
    status,
    statusText: "",
    json: async () => body,
  } as Response);
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("api client", () => {
  it("POSTs a query + provider to create research (happy path)", async () => {
    const fetchMock = mockFetch(202, { id: "abc", status: "pending" });
    vi.stubGlobal("fetch", fetchMock);

    const res = await createResearch("hello", "gemini");
    expect(res).toEqual({ id: "abc", status: "pending" });

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toContain("/research");
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body)).toEqual({ query: "hello", provider: "gemini" });
  });

  it("throws ApiError with the backend detail on failure", async () => {
    vi.stubGlobal("fetch", mockFetch(404, { detail: "Research session not found" }));
    await expect(getSession("nope")).rejects.toMatchObject({
      name: "ApiError",
      status: 404,
      message: "Research session not found",
    });
  });

  it("builds export URLs", () => {
    expect(exportUrl("abc", "pdf")).toContain("/research/abc/export?format=pdf");
  });

  it("ApiError carries the status code", () => {
    const err = new ApiError("boom", 500);
    expect(err.status).toBe(500);
  });
});
