import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { ReportView } from "@/components/ReportView";
import type { Report } from "@/lib/types";

const report: Report = {
  title: "My Report",
  executive_summary: "Summary with a citation [S1].",
  sections: [
    {
      heading: "Findings",
      type: "text",
      confidence: "High",
      body: "A detailed point [S1].",
      list_items: null,
      table: null,
    },
  ],
  risks_limitations: ["a caveat [S1]"],
  next_steps: ["do more"],
};

describe("ReportView", () => {
  it("renders title, sections, risks and next steps", () => {
    render(<ReportView report={report} />);
    expect(screen.getByText("My Report")).toBeInTheDocument();
    expect(screen.getByText("Findings")).toBeInTheDocument();
    expect(screen.getByText("High confidence")).toBeInTheDocument();
    expect(screen.getByText(/Risks & Limitations/i)).toBeInTheDocument();
    expect(screen.getByText("do more")).toBeInTheDocument();
  });

  it("renders [S1] citations as links to the source panel", () => {
    const { container } = render(<ReportView report={report} />);
    const link = container.querySelector('a[href="#source-S1"]');
    expect(link).not.toBeNull();
    expect(link?.textContent).toBe("S1");
  });
});
