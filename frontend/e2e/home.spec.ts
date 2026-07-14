import { test, expect } from "@playwright/test";

// Happy-path e2e: the home page renders the core research controls. (A full
// submit→report→export flow requires a running backend + LLM; this smoke test
// covers the entry point deterministically.)
test("home page shows the research form and model options", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByRole("heading", { name: /what do you want to research/i })).toBeVisible();
  await expect(page.getByPlaceholder(/ask a research question/i)).toBeVisible();
  await expect(page.getByRole("button", { name: /^research$/i })).toBeVisible();

  // Model selector: Ollama + Gemini selectable, Anthropic disabled.
  await expect(page.getByText("Google Gemini")).toBeVisible();
  const anthropic = page.getByRole("button", { name: /Anthropic Claude/i });
  await expect(anthropic).toBeDisabled();
});

// Failure-path e2e: an unknown session id surfaces a friendly not-found message.
test("unknown research session shows a not-found message", async ({ page }) => {
  await page.goto("/research/does-not-exist");
  await expect(page.getByText(/not found|could not reach/i)).toBeVisible();
});
