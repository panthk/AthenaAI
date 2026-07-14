import { describe, expect, it } from "vitest";
import { splitCitations } from "@/lib/citations";

describe("splitCitations", () => {
  it("splits text with citations into segments", () => {
    const segs = splitCitations("A claim [S1] and another [S2].");
    expect(segs).toEqual([
      { kind: "text", value: "A claim " },
      { kind: "citation", id: "S1" },
      { kind: "text", value: " and another " },
      { kind: "citation", id: "S2" },
      { kind: "text", value: "." },
    ]);
  });

  it("handles text with no citations (failure path)", () => {
    const segs = splitCitations("no citations here");
    expect(segs).toEqual([{ kind: "text", value: "no citations here" }]);
  });

  it("handles adjacent citations", () => {
    const segs = splitCitations("[S1][S2]");
    expect(segs).toEqual([
      { kind: "citation", id: "S1" },
      { kind: "citation", id: "S2" },
    ]);
  });
});
