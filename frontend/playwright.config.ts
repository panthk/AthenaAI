import { defineConfig, devices } from "@playwright/test";

// End-to-end tests (Milestone 4). These drive a real browser against a running
// frontend, so they live apart from the Vitest unit/component tests.
//
// To run: start the backend + frontend, then:
//   npx playwright install chromium   # one-time browser download
//   npm run test:e2e
export default defineConfig({
  testDir: "./e2e",
  timeout: 30_000,
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost:3000",
    trace: "on-first-retry",
  },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
  ],
});
