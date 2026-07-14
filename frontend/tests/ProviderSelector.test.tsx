import { describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { ProviderSelector } from "@/components/ProviderSelector";

describe("ProviderSelector", () => {
  it("shows Anthropic as disabled 'coming soon'", () => {
    render(<ProviderSelector value="ollama" onChange={() => {}} />);
    const anthropic = screen.getByRole("button", { name: /Anthropic Claude/i });
    expect(anthropic).toBeDisabled();
    // "coming soon" appears both as a badge and as the blurb.
    expect(screen.getAllByText(/coming soon/i).length).toBeGreaterThan(0);
  });

  it("selects an available provider on click", () => {
    const onChange = vi.fn();
    render(<ProviderSelector value="ollama" onChange={onChange} />);
    fireEvent.click(screen.getByRole("button", { name: /Google Gemini/i }));
    expect(onChange).toHaveBeenCalledWith("gemini");
  });

  it("does not fire onChange for the disabled provider", () => {
    const onChange = vi.fn();
    render(<ProviderSelector value="ollama" onChange={onChange} />);
    fireEvent.click(screen.getByRole("button", { name: /Anthropic Claude/i }));
    expect(onChange).not.toHaveBeenCalled();
  });
});
