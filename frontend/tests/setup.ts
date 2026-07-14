// Vitest setup for component tests: jest-dom matchers + DOM cleanup between tests
// (RTL's auto-cleanup only registers with Vitest globals, which we don't enable).
import "@testing-library/jest-dom/vitest";
import { afterEach } from "vitest";
import { cleanup } from "@testing-library/react";

afterEach(() => {
  cleanup();
});
