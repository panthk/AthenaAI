import type { Report } from "@/lib/types";
import { CitationText } from "./CitationText";
import { SectionRenderer } from "./SectionRenderer";

// The centered report: title, executive summary, typed sections, risks, next
// steps (PRD §11.9 / §14.2).
export function ReportView({ report }: { report: Report }) {
  return (
    <article>
      <h1 className="mb-4 text-3xl font-bold">{report.title}</h1>

      <div className="mb-6 rounded-lg border border-athena/20 bg-athena/5 p-4">
        <h2 className="mb-1 text-sm font-semibold uppercase tracking-wide text-athena">
          Executive Summary
        </h2>
        <p className="leading-relaxed">
          <CitationText text={report.executive_summary} />
        </p>
      </div>

      {report.sections.map((section, i) => (
        <SectionRenderer key={i} section={section} />
      ))}

      {report.risks_limitations.length > 0 && (
        <section className="mb-6 rounded-lg border border-amber-300 bg-amber-50 p-4">
          <h3 className="mb-2 text-lg font-semibold text-amber-900">
            Risks &amp; Limitations
          </h3>
          <ul className="list-disc space-y-1 pl-6 text-amber-900">
            {report.risks_limitations.map((risk, i) => (
              <li key={i}>
                <CitationText text={risk} />
              </li>
            ))}
          </ul>
        </section>
      )}

      {report.next_steps.length > 0 && (
        <section className="mb-6">
          <h3 className="mb-2 text-lg font-semibold">Next Steps</h3>
          <ul className="list-disc space-y-1 pl-6">
            {report.next_steps.map((step, i) => (
              <li key={i}>
                <CitationText text={step} />
              </li>
            ))}
          </ul>
        </section>
      )}
    </article>
  );
}
