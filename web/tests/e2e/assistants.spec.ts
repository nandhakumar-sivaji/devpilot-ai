import { expect, signIn, test } from "./helpers";

// The queue, the worker, the agents and the database are real. The language model is a stand-in
// (api/tests/ai_stub.py) that marks every answer with "Test provider answer."

const cases = [
  ["requirements", "Analyze Requirements", "Customer management", "find a customer by name"],
  ["architecture", "Design Architecture", "Customer platform", "Modular monolith"],
  ["code-review", "Review Code", "Average function", "Division by zero"],
  ["testing", "Generate Tests", "Average function tests", "average of numbers"],
  ["bugs", "Investigate Bug", "Missing user record", "The query found no user."],
  ["devops", "Analyze Problem", "Build runs out of space", "No space left"],
] as const;

for (const [path, submit, title, content] of cases) {
  test(`${path}: a run finishes, and its result is saved`, async ({ page }) => {
    await signIn(page);
    await page.goto(`/dashboard/${path}`);
    // An empty form explains what is missing and sends nothing.
    await page.getByRole("button", { name: submit }).click();
    await expect(page.getByRole("main").getByRole("alert")).toBeVisible();

    await page.getByRole("button", { name: "Fill in an Example" }).click();
    await page.getByLabel("Project (optional)").selectOption({ label: "Customer portal" });
    await page.getByRole("button", { name: submit }).click();
    await expect(page).toHaveURL(new RegExp(`/dashboard/${path}/[0-9a-f-]{36}$`), {
      timeout: 45_000,
    });
    await expect(page.getByRole("heading", { level: 1, name: title, exact: true })).toBeVisible();
    await expect(page.getByTestId("result-summary")).toContainText("Test provider answer.");
    await expect(page.getByText(new RegExp(content)).first()).toBeVisible();
    await page.reload();
    await expect(page.getByTestId("result-summary")).toContainText("Test provider answer.");
    await page.goto(`/dashboard/${path}`);
    await expect(page.getByRole("link", { name: new RegExp(`^${title}`) }).first()).toBeVisible();
  });
}

test("a review shows severity and the source lines", async ({ page }) => {
  await signIn(page);
  await page.goto("/dashboard/code-review");
  await page.getByLabel("Code", { exact: true }).fill("def f(v):\n    return sum(v) / len(v)\n");
  await page.getByLabel("File name").fill("stats.py");
  await page.getByRole("button", { name: "Review Code" }).click();
  const finding = page.getByRole("listitem").filter({ hasText: "Division by zero" });
  await expect(finding.getByText("High", { exact: true })).toBeVisible({ timeout: 45_000 });
  await expect(finding.getByText("stats.py, line 2")).toBeVisible();
  await expect(finding.getByLabel("Source of Division by zero")).toContainText("return sum(v)");
  await expect(page.getByText("does not mean that the code is secure")).toBeVisible();
});

test("a result can be edited, saved and deleted", async ({ page }) => {
  await signIn(page);
  await page.goto("/dashboard/requirements");
  await page.getByRole("button", { name: "Fill in an Example" }).click();
  await page.getByRole("button", { name: "Analyze Requirements" }).click();
  await expect(page.getByTestId("result-summary")).toBeVisible({ timeout: 45_000 });
  await page.getByRole("button", { name: "Edit" }).click();
  await page.getByLabel("Title", { exact: true }).first().fill("Edited by hand");
  await page.getByRole("button", { name: "Add to open questions" }).click();
  await page.getByLabel("Open questions 2", { exact: true }).fill("Who pays?");
  await page.getByRole("button", { name: "Save Changes" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Edited by hand" })).toBeVisible();
  await page.reload();
  await expect(page.getByText("Who pays?")).toBeVisible();
  await page.getByRole("button", { name: "Delete" }).click();
  await page.getByRole("button", { name: "Delete Result" }).click();
  await expect(page).toHaveURL(/\/dashboard\/requirements$/);
  await expect(page.getByRole("link", { name: /Edited by hand/ })).toHaveCount(0);
});

test("architecture diagrams are drawn", async ({ page }) => {
  await signIn(page);
  await page.goto("/dashboard/architecture");
  await page.getByRole("button", { name: "Fill in an Example" }).click();
  await page.getByRole("button", { name: "Design Architecture" }).click();
  for (const name of ["Architecture diagram", "Database diagram"])
    await expect(page.getByRole("img", { name }).locator("svg")).toBeVisible({ timeout: 60_000 });
  await expect(page.getByRole("img", { name: "Architecture diagram" })).toContainText('API "v1"');
});

test("the whole journey: home, sign in, workspace, saved result, history, sign out", async ({
  page,
}) => {
  test.setTimeout(240_000);
  await page.goto("/");
  await page.getByRole("banner").getByRole("link", { name: "Sign In" }).click();
  await expect(page.getByRole("heading", { name: "Welcome Back to DevPilot AI" })).toBeVisible();
  await signIn(page);
  await page
    .getByRole("navigation", { name: "Dashboard" })
    .getByRole("link", { name: "AI Workspace" })
    .click();
  await page
    .getByLabel("Message")
    .fill("Please review this:\n```python\ndef f(v):\n    return 1\n```");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page).toHaveURL(/\/dashboard\/workspace\/[0-9a-f-]{36}$/);
  await page.getByRole("link", { name: "Open Average function" }).click({ timeout: 45_000 });
  await expect(page.getByTestId("result-summary")).toBeVisible();
  await page.getByRole("link", { name: "see how the agent worked" }).click();
  await expect(page.getByText("Chose the Code Reviewer")).toBeVisible();
  await expect(page.getByText("Succeeded")).toBeVisible();
  await page.getByRole("button", { name: "Your account" }).click();
  await page.getByRole("menuitem", { name: "Sign Out" }).click();
  await expect(page).toHaveURL(/\/login$/);
});

test("a failure of the AI provider is explained and nothing is saved", async ({ page }) => {
  await signIn(page);
  await page.goto("/dashboard/bugs");
  await page.getByLabel("Error message").fill("stub-provider-failure");
  await page.getByRole("button", { name: "Investigate Bug" }).click();
  await expect(
    page.getByRole("alert").filter({ hasText: "The AI provider refused the API key." }),
  ).toBeVisible({ timeout: 45_000 });
  await expect(page).toHaveURL(/\/dashboard\/bugs$/);
  await page.goto("/dashboard/history");
  await expect(page.getByText("Failed").first()).toBeVisible();
});
