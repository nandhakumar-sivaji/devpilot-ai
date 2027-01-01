import { demo, expect, signIn, test } from "./helpers";

test("landing page explains the product and its links work", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toHaveAccessibleName(
    "Build Better Software. Develop Smarter with AI.",
  );
  for (const name of [
    "AI Requirements Analyst",
    "AI Architecture Designer",
    "AI Code Reviewer",
    "AI Testing Engineer",
    "AI Bug Investigator",
    "AI DevOps Assistant",
  ]) {
    await expect(page.getByRole("heading", { name })).toBeAttached();
  }
  const nav = page.getByRole("navigation", { name: "Main" });
  for (const [name, hash] of [
    ["Product", "product"],
    ["Features", "features"],
    ["How it works", "how-it-works"],
    ["Technology", "technology"],
  ]) {
    await nav.getByRole("link", { name }).click();
    await expect(page).toHaveURL(new RegExp(`#${hash}$`));
    await expect(page.locator(`#${hash}`)).toBeInViewport();
  }
  await nav.getByRole("link", { name: "Documentation" }).click();
  await expect(page.getByRole("heading", { name: "Documentation", level: 1 })).toBeVisible();
  const footer = page.getByRole("contentinfo");
  for (const name of ["About DevPilot AI", "Documentation", "GitHub", "Features", "Security"]) {
    await expect(footer.getByRole("link", { name, exact: true })).toBeVisible();
  }
  await page.goto("/");
  await page.getByRole("link", { name: "Start Building" }).click();
  await expect(page).toHaveURL(/\/register$/);
});

test("landing page fits a phone", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  for (const path of ["/", "/docs", "/login"]) {
    await page.goto(path);
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth,
    );
    expect(overflow, path).toBeLessThanOrEqual(0);
  }
  await page.goto("/");
  await page.getByRole("button", { name: "Open menu" }).click();
  await page
    .getByRole("navigation", { name: "Mobile" })
    .getByRole("link", { name: "Features" })
    .click();
  await expect(page).toHaveURL(/#features$/);
});

test.describe("signing in", () => {
  test.use({ allowErrors: [/401/] });

  test("refuses a wrong password, accepts the right one, and signs out", async ({
    page,
    context,
  }) => {
    await page.goto("/dashboard/projects");
    await expect(page).toHaveURL(/\/login\?next=%2Fdashboard%2Fprojects$/);
    await page.getByRole("button", { name: "Sign In" }).click();
    await expect(page.getByText("Enter your email address.")).toBeVisible();

    await page.getByLabel("Email address").fill(demo.email);
    await page.getByLabel("Password", { exact: true }).fill("wrong-Password-1");
    await page.getByRole("button", { name: "Sign In" }).click();
    await expect(page.getByText("The email or password is incorrect.")).toBeVisible();

    await page.getByLabel("Password", { exact: true }).fill(demo.password);
    await page.getByRole("button", { name: "Sign In" }).click();
    await expect(page).toHaveURL(/\/dashboard\/projects$/);
    const stored = await page.evaluate(
      () => JSON.stringify({ ...localStorage, ...sessionStorage }) + document.cookie,
    );
    expect(stored).not.toContain("dp_access");
    expect(stored).not.toContain("dp_refresh");

    // Someone who is signed in does not need the login page.
    await page.goto("/login");
    await expect(page).toHaveURL(/\/dashboard$/);

    // An expired access cookie is renewed without the user noticing.
    await context.clearCookies({ name: "dp_access" });
    await page.reload();
    await expect(page.getByRole("heading", { name: "Welcome, Demo" })).toBeVisible();

    await page.getByRole("button", { name: "Your account" }).click();
    await page.getByRole("menuitem", { name: "Sign Out" }).click();
    await expect(page).toHaveURL(/\/login$/);
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/\/login/);
  });
});

test("dashboard shows the workspace, real numbers and working navigation", async ({ page }) => {
  await signIn(page);
  await expect(page.getByRole("button", { name: "Workspace: Demo Studio" })).toBeVisible();
  await expect(page.getByTestId("stat-projects")).toHaveText("3");
  await expect(page.getByText("3 sample")).toBeVisible();
  const nav = page.getByRole("navigation", { name: "Dashboard" });
  for (const name of ["AI Workspace", "Projects", "Repositories", "Agent History", "Settings"]) {
    await nav.getByRole("link", { name }).click();
    await expect(
      page.getByRole("heading", { level: 1, name: new RegExp(name, "i") }),
    ).toBeVisible();
  }
  await page.getByRole("button", { name: "Notifications, 1 unread" }).click();
  await expect(page.getByText("Welcome to DevPilot AI")).toBeVisible();
});

test("a project can be created, found, changed, archived and deleted", async ({ page }) => {
  await signIn(page);
  await page.getByRole("link", { name: "New Project" }).click();
  await page.getByLabel("Name", { exact: true }).fill("Billing engine");
  await page.getByLabel("Description").fill("Sends invoices.");
  await page.getByRole("button", { name: "Create Project" }).click();
  await expect(page.getByRole("heading", { name: "Billing engine", level: 1 })).toBeVisible();
  await page.goto("/dashboard");
  await expect(page.getByRole("link", { name: "Created project Billing engine" })).toBeVisible();

  await page.keyboard.press("Control+k");
  await page.getByLabel("Search text").fill("billing");
  await page.getByRole("dialog").getByRole("link", { name: "Billing engine" }).click();

  await page.getByRole("button", { name: "Edit" }).click();
  await page.getByLabel("Name", { exact: true }).fill("Billing service");
  await page.getByRole("button", { name: "Save Project" }).click();
  await expect(page.getByRole("heading", { name: "Billing service", level: 1 })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "Billing service", level: 1 })).toBeVisible();

  await page.getByRole("button", { name: "Add Repository" }).click();
  await page
    .getByLabel("Repository", { exact: true })
    .fill("https://github.com/octocat/hello-world");
  await page.getByRole("dialog").getByRole("button", { name: "Add Repository" }).click();
  await expect(page.getByText("octocat/hello-world", { exact: true })).toBeVisible();

  await page.getByRole("button", { name: "Archive" }).click();
  await expect(page.getByText("Archived", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Delete" }).click();
  await page.getByRole("button", { name: "Delete Project" }).click();
  await expect(page).toHaveURL(/\/dashboard\/projects$/);
  await expect(page.getByText("Billing service")).toHaveCount(0);
});

test("a new account gets its own empty workspace", async ({ page }) => {
  await page.goto("/register");
  await page.getByLabel("Your name").fill("Grace Hopper");
  await page.getByLabel("Email address").fill("grace@example.com");
  await page.getByLabel("Password", { exact: true }).fill("compiler-1952");
  await page.getByRole("button", { name: "Create Account" }).click();
  await expect(page.getByRole("heading", { name: "Welcome, Grace" })).toBeVisible();
  await expect(page.getByTestId("stat-projects")).toHaveText("0");
  await expect(page.getByText("Customer portal")).toHaveCount(0);
  await page.getByRole("button", { name: "Get a new confirmation link" }).click();
  await expect(page.getByText("nothing was sent")).toBeVisible();
});

test("the theme choice is kept", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("html")).toHaveClass(/dark/);
  await page.getByRole("button", { name: "Switch between light and dark" }).click();
  await expect(page.locator("html")).toHaveClass(/light/);
  await page.reload();
  await expect(page.locator("html")).toHaveClass(/light/);
});
