import { defineConfig, devices } from "@playwright/test";

const python = process.platform === "win32" ? ".venv\\Scripts\\python.exe" : ".venv/bin/python";

export default defineConfig({
  testDir: "tests/e2e",
  // One at a time: the tests share one database and small computers struggle with more.
  workers: 1,
  timeout: 120_000,
  retries: 0,
  expect: { timeout: 20_000 },
  reporter: [["list"]],
  use: {
    baseURL: "http://localhost:3110",
    channel: process.env.CI ? undefined : "chrome",
    screenshot: "only-on-failure",
  },
  projects: [
    {
      name: "chrome",
      use: { ...devices["Desktop Chrome"], viewport: { width: 1360, height: 850 } },
    },
  ],
  webServer: [
    {
      command: `${python} -m tests.e2e_server`,
      cwd: "../api",
      url: "http://127.0.0.1:8110/api/v1/health/ready",
      env: { TEST_WEB_URL: "http://localhost:3110" },
      timeout: 180_000,
    },
    {
      command: "npx next build && npx next start -H localhost -p 3110",
      url: "http://localhost:3110",
      env: { API_URL: "http://127.0.0.1:8110", NEXT_DIST_DIR: ".next-e2e" },
      timeout: 400_000,
    },
  ],
});
