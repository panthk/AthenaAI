// Splits report text into plain-text and citation segments so the UI can render
// inline [S1] markers as clickable links to the source panel.

export interface TextSegment {
  kind: "text";
  value: string;
}

export interface CitationSegment {
  kind: "citation";
  id: string; // "S1"
}

export type Segment = TextSegment | CitationSegment;

const CITATION_RE = /\[(S\d+)\]/g;

export function splitCitations(text: string): Segment[] {
  const segments: Segment[] = [];
  let lastIndex = 0;
  for (const match of text.matchAll(CITATION_RE)) {
    const start = match.index ?? 0;
    if (start > lastIndex) {
      segments.push({ kind: "text", value: text.slice(lastIndex, start) });
    }
    segments.push({ kind: "citation", id: match[1] });
    lastIndex = start + match[0].length;
  }
  if (lastIndex < text.length) {
    segments.push({ kind: "text", value: text.slice(lastIndex) });
  }
  return segments;
}
