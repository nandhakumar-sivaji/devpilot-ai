import { describe, expect, it } from "vitest";
import { registerSchema, resetSchema } from "@/features/auth/schemas";
import { safeNext, timeAgo } from "@/lib/utils";

describe("safeNext", () => {
  it("keeps dashboard paths", () => {
    expect(safeNext("/dashboard")).toBe("/dashboard");
    expect(safeNext("/dashboard/projects?new=1")).toBe("/dashboard/projects?new=1");
  });
  it.each([
    null,
    "",
    "https://evil.example",
    "//evil.example",
    "/dashboardx",
    "/login",
    "/dashboard\\..\\x",
  ])("replaces %s", (value) => expect(safeNext(value)).toBe("/dashboard"));
});

describe("timeAgo", () => {
  const now = Date.parse("2026-01-10T12:00:00Z");
  it.each([
    ["2026-01-10T11:59:40Z", "just now"],
    ["2026-01-10T11:55:00Z", "5 minutes ago"],
    ["2026-01-09T12:00:00Z", "yesterday"],
    ["2025-10-01T12:00:00Z", "Oct 1, 2025"],
  ])("%s", (iso, text) => expect(timeAgo(iso, now)).toBe(text));
});

describe("account forms", () => {
  it.each(["short1", "onlyletters", "1234567890123"])("refuses the password %s", (password) => {
    expect(registerSchema.safeParse({ full_name: "A", email: "a@b.co", password }).success).toBe(
      false,
    );
  });
  it("needs matching passwords", () => {
    const result = resetSchema.safeParse({ password: "long-enough-1", confirm: "different-1" });
    expect(result.error?.issues[0].message).toBe("The passwords do not match.");
  });
});
