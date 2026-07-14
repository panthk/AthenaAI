import type { ReportSection } from "@/lib/types";
import { CitationText } from "./CitationText";
import { ConfidenceBadge } from "./ConfidenceBadge";

// Renders one report section according to its type (text / list / table).
export function SectionRenderer({ section }: { section: ReportSection }) {
  return (
    <section className="mb-6">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-lg font-semibold">{section.heading}</h3>
        <ConfidenceBadge confidence={section.confidence} />
      </div>

      {section.type === "list" && section.list_items && (
        <ul className="list-disc space-y-1 pl-6">
          {section.list_items.map((item, i) => (
            <li key={i}>
              <CitationText text={item} />
            </li>
          ))}
        </ul>
      )}

      {section.type === "comparison_table" && section.table && (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr>
                {section.table.columns.map((col, i) => (
                  <th
                    key={i}
                    className="border border-gray-300 bg-gray-50 px-3 py-2 text-left font-semibold"
                  >
                    <CitationText text={col} />
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {section.table.rows.map((row, r) => (
                <tr key={r}>
                  {row.map((cell, c) => (
                    <td key={c} className="border border-gray-300 px-3 py-2 align-top">
                      <CitationText text={cell} />
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {section.body && (
        <p className="whitespace-pre-wrap leading-relaxed">
          <CitationText text={section.body} />
        </p>
      )}
    </section>
  );
}
