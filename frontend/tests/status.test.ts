import { describe, expect, it } from "vitest";
import {
  currentStep,
  isFailed,
  isTerminal,
  statusLabel,
  PIPELINE_STEPS,
} from "@/lib/status";

describe("status helpers", () => {
  it("maps running statuses to the right step", () => {
    expect(currentStep("planning")).toBe(0);
    expect(currentStep("researching")).toBe(1);
    expect(currentStep("critiquing")).toBe(2);
    expect(currentStep("reporting")).toBe(3);
  });

  it("marks completed as past the last step", () => {
    expect(currentStep("completed")).toBe(PIPELINE_STEPS.length);
  });

  it("detects terminal states", () => {
    expect(isTerminal("completed")).toBe(true);
    expect(isTerminal("failed_no_sources")).toBe(true);
    expect(isTerminal("researching")).toBe(false);
    expect(isTerminal("refining")).toBe(false); // keeps polling
  });

  it("detects failures", () => {
    expect(isFailed("failed_report")).toBe(true);
    expect(isFailed("completed")).toBe(false);
  });

  it("labels statuses", () => {
    expect(statusLabel("researching")).toBe("Researching…");
    expect(statusLabel("completed")).toBe("Completed");
    expect(statusLabel("failed")).toBe("Failed");
  });
});
