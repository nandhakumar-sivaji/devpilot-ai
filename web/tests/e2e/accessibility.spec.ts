import AxeBuilder from "@axe-core/playwright";
import { expect, signIn, test } from "./helpers";

const publicPages = ["/", "/docs", "/login", "/register", "/forgot-password"];
const appPages = [
  "/dashboard",
  "/dashboard/projects",
  "/dashboard/repositories",
  "/dashboard/history",
  "/dashboard/settings",
  "/dashboard/workspace",
  "/dashboard/requirements",
  "/dashboard/code-review",
  "/dashboard/bugs",
  "/dashboard/devops",
];

for (const theme of ["dark", "light"] as const) {
  test(`no accessibility problems in the ${theme} theme`, async ({ page }) => {
    test.setTimeout(400_000);
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.addInitScript((value) => localStorage.setItem("theme", value), theme);
    const check = async (path: string) => {
      await page.goto(path);
      await page.waitForLoadState("networkidle");
      const { violations } = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
        .analyze();
      const found = violations.flatMap((v) => v.nodes.map((n) => `${v.id}: ${n.target.join(" ")}`));
      expect.soft(found, `${theme} ${path}`).toEqual([]);
    };
    for (const path of publicPages) await check(path);
    await signIn(page);
    for (const path of appPages) await check(path);
    // The two sample results show most of the parts that results are made of.
    for (const [list, name] of [
      ["/dashboard/requirements", /^Order tracking/],
      ["/dashboard/code-review", /^Stock update/],
    ] as const) {
      await page.goto(list);
      const href = await page.getByRole("link", { name }).getAttribute("href");
      await check(href!);
    }
  });
}
