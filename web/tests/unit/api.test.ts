import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "@/services/api";

const reply = (status: number, body: unknown = {}) =>
  new Response(JSON.stringify(body), { status });
const fetchMock = vi.fn<typeof fetch>();

beforeEach(() => {
  vi.stubGlobal("fetch", fetchMock);
  document.cookie = "dp_csrf=token-1";
  localStorage.setItem("devpilot-workspace", "org-1");
});
afterEach(() => {
  fetchMock.mockReset();
  document.cookie = "dp_csrf=; max-age=0";
});

describe("api", () => {
  it("sends the CSRF token and workspace with changes", async () => {
    fetchMock.mockResolvedValue(reply(200));
    await api("/projects", { method: "POST", body: { name: "x" } });
    expect(fetchMock.mock.calls[0][1]?.headers).toMatchObject({
      "X-CSRF-Token": "token-1",
      "X-Organization-Id": "org-1",
    });
  });

  it("refreshes once for several expired requests, then repeats them", async () => {
    let fresh = false;
    fetchMock.mockImplementation(async (url) => {
      if (String(url).endsWith("/auth/refresh")) {
        fresh = true;
        return reply(200);
      }
      return fresh ? reply(200, { ok: true }) : reply(401);
    });
    await expect(Promise.all([api("/a"), api("/b"), api("/c")])).resolves.toHaveLength(3);
    expect(
      fetchMock.mock.calls.filter(([url]) => String(url).endsWith("/auth/refresh")),
    ).toHaveLength(1);
  });

  it("does not refresh after a wrong password", async () => {
    fetchMock.mockResolvedValue(
      reply(401, { error: { code: "invalid_credentials", message: "No", details: null } }),
    );
    await expect(api("/auth/login", { method: "POST", body: {} })).rejects.toMatchObject({
      message: "No",
    });
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("explains a lost connection and a broken reply", async () => {
    fetchMock.mockRejectedValueOnce(new TypeError("failed"));
    await expect(api("/a")).rejects.toMatchObject({ code: "network_error" });
    fetchMock.mockResolvedValueOnce(new Response("<html>", { status: 502 }));
    await expect(api("/a")).rejects.toBeInstanceOf(ApiError);
  });
});
