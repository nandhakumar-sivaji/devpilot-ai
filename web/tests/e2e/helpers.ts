import { test as base, expect, type Page } from "@playwright/test";

export const demo = { email: "demo@devpilot.local", password: "seed-only-Password-1" };

/** Fails a test when the browser console shows an error that the test did not expect. */
export const test = base.extend<{ allowErrors: RegExp[] }>({
  allowErrors: [[], { option: true }],
  page: async ({ page, allowErrors }, run) => {
    const errors: string[] = [];
    page.on("pageerror", (error) => errors.push(error.message));
    page.on("console", (message) => {
      if (message.type() === "error") errors.push(`${message.text()} ${message.location().url}`);
    });
    await run(page);
    expect(errors.filter((e) => !allowErrors.some((pattern) => pattern.test(e)))).toEqual([]);
  },
});

export async function signIn(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Email address").fill(demo.email);
  await page.getByLabel("Password", { exact: true }).fill(demo.password);
  await page.getByRole("button", { name: "Sign In" }).click();
  await expect(page.getByRole("heading", { name: "Welcome, Demo" })).toBeVisible();
}

export { expect };
