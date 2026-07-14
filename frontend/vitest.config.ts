import { defineConfig } from "vitest/config";
import { resolve } from "node:path";

export default defineConfig({
  // Use React's automatic JSX runtime so component tests don't need to import React.
  esbuild: { jsx: "automatic" },
  resolve: {
    alias: { "@": resolve(__dirname, ".") },
  },
  test: {
    // Pure-logic tests run in node; component tests (.test.tsx) run in jsdom.
    environment: "node",
    environmentMatchGlobs: [["tests/**/*.test.tsx", "jsdom"]],
    setupFiles: ["./tests/setup.ts"],
    include: ["tests/**/*.test.{ts,tsx}"],
  },
});
