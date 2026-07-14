import { describe, expect, it } from "vitest";
import { PROVIDERS, DEFAULT_PROVIDER } from "@/lib/providers";

describe("providers", () => {
  it("offers ollama and gemini as selectable", () => {
    const available = PROVIDERS.filter((p) => p.available).map((p) => p.id);
    expect(available).toContain("ollama");
    expect(available).toContain("gemini");
  });

  it("shows anthropic but marks it unavailable (coming soon)", () => {
    const anthropic = PROVIDERS.find((p) => p.id === "anthropic");
    expect(anthropic).toBeDefined();
    expect(anthropic?.available).toBe(false);
  });

  it("defaults to an available provider", () => {
    const def = PROVIDERS.find((p) => p.id === DEFAULT_PROVIDER);
    expect(def?.available).toBe(true);
  });
});
