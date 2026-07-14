import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { SourcePanel } from "@/components/SourcePanel";
import type { MergedSource } from "@/lib/types";

const source: MergedSource = {
  id: "S1",
  title: "Example Doc",
  url: "https://a.com/1",
  domain: "a.com",
  source_type: "official_docs",
  published_date: null,
  snippet: "a snippet",
  quality: 5,
};

describe("SourcePanel", () => {
  it("renders each source with an anchor id for citation jumps (happy path)", () => {
    const { container } = render(<SourcePanel sources={[source]} />);
    expect(screen.getByText("Example Doc")).toBeInTheDocument();
    expect(screen.getByText("quality 5/5")).toBeInTheDocument();
    // Anchored by id="source-S1" so [S1] citations can jump to it.
    expect(container.querySelector("#source-S1")).not.toBeNull();
  });

  it("renders an empty state when there are no sources (failure path)", () => {
    render(<SourcePanel sources={[]} />);
    expect(screen.getByText(/no sources/i)).toBeInTheDocument();
  });
});
