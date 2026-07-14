import { splitCitations } from "@/lib/citations";

// Renders report text, turning inline [S1] markers into links that jump to the
// matching source in the source panel (anchored by id="source-S1").
export function CitationText({ text }: { text: string }) {
  const segments = splitCitations(text);
  return (
    <>
      {segments.map((seg, i) =>
        seg.kind === "text" ? (
          <span key={i}>{seg.value}</span>
        ) : (
          <a
            key={i}
            href={`#source-${seg.id}`}
            className="mx-0.5 rounded bg-athena/10 px-1 text-xs font-semibold text-athena hover:bg-athena/20"
          >
            {seg.id}
          </a>
        ),
      )}
    </>
  );
}
