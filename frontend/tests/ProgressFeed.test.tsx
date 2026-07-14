import { describe, expect, it, beforeEach, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { ProgressFeed } from "@/components/ProgressFeed";
import type { ProgressEvent } from "@/lib/types";

beforeEach(() => {
  // jsdom doesn't implement scrollIntoView (used to auto-scroll the feed).
  Element.prototype.scrollIntoView = vi.fn();
});

function ev(seq: number, message: string, phase = "researching"): ProgressEvent {
  return { seq, phase, message, created_at: "2026-07-11T00:00:00Z" };
}

describe("ProgressFeed", () => {
  it("renders each activity message (happy path)", () => {
    render(
      <ProgressFeed
        events={[ev(1, "Research started", "intake"), ev(2, "Researched: A (5 sources)")]}
        running
      />,
    );
    expect(screen.getByText("Research started")).toBeInTheDocument();
    expect(screen.getByText("Researched: A (5 sources)")).toBeInTheDocument();
  });

  it("shows an empty state before anything happens", () => {
    render(<ProgressFeed events={[]} running />);
    expect(screen.getByText(/starting up/i)).toBeInTheDocument();
  });

  it("highlights a failure event (failure path)", () => {
    render(<ProgressFeed events={[ev(1, "No usable sources found — stopping", "failed")]} running={false} />);
    const item = screen.getByText(/no usable sources/i);
    expect(item).toHaveClass("text-rose-700");
  });
});
