import type { MergedSource } from "@/lib/types";

// The source viewer (PRD §14.3): each source shows title, domain, quality, a
// link to the original, and its snippet. Anchored by id so [S1] citations in
// the report can jump straight to it.
export function SourcePanel({ sources }: { sources: MergedSource[] }) {
  if (sources.length === 0) {
    return <p className="text-sm text-gray-500">No sources.</p>;
  }
  return (
    <div className="space-y-3">
      <h2 className="text-lg font-semibold">Sources ({sources.length})</h2>
      {sources.map((source) => (
        <div
          key={source.id}
          id={`source-${source.id}`}
          className="scroll-mt-4 rounded-lg border border-gray-200 bg-white p-3 text-sm"
        >
          <div className="mb-1 flex items-center justify-between gap-2">
            <span className="rounded bg-athena/10 px-1.5 py-0.5 text-xs font-semibold text-athena">
              {source.id}
            </span>
            <span
              title="Source quality (1-5)"
              className="text-xs text-gray-500"
            >
              quality {source.quality}/5
            </span>
          </div>
          <a
            href={source.url}
            target="_blank"
            rel="noopener noreferrer"
            className="font-medium text-athena hover:underline"
          >
            {source.title}
          </a>
          <div className="text-xs text-gray-500">{source.domain}</div>
          {source.snippet && (
            <p className="mt-1 text-gray-600">{source.snippet}</p>
          )}
        </div>
      ))}
    </div>
  );
}
