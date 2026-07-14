import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { ProgressIndicator } from "@/components/ProgressIndicator";

describe("ProgressIndicator", () => {
  it("renders the pipeline steps while running (happy path)", () => {
    render(<ProgressIndicator status="researching" />);
    expect(screen.getByText("Planning")).toBeInTheDocument();
    expect(screen.getByText("Researching…")).toBeInTheDocument();
    expect(screen.getByText("Critiquing")).toBeInTheDocument();
    expect(screen.getByText("Reporting")).toBeInTheDocument();
  });

  it("renders a failure message on a failed status (failure path)", () => {
    render(<ProgressIndicator status="failed_no_sources" />);
    expect(screen.getByText(/no usable sources/i)).toBeInTheDocument();
    // The step list is not shown once failed.
    expect(screen.queryByText("Researching…")).not.toBeInTheDocument();
  });
});
