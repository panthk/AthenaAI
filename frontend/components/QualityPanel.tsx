"use client";

import { useEffect, useState } from "react";
import { getMetrics, getEvaluation } from "@/lib/api";
import type { Evaluation, SessionMetrics } from "@/lib/types";

// Surfaces the Milestone 4 quality signals: analytics metrics (PRD §23) and the
// benchmark evaluation (PRD §24) for a completed session.
export function QualityPanel({ sessionId }: { sessionId: string }) {
  const [metrics, setMetrics] = useState<SessionMetrics | null>(null);
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null);

  useEffect(() => {
    getMetrics(sessionId).then(setMetrics).catch(() => setMetrics(null));
    getEvaluation(sessionId).then(setEvaluation).catch(() => setEvaluation(null));
  }, [sessionId]);

  if (!metrics && !evaluation) return null;

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-4">
      <h2 className="mb-3 text-lg font-semibold">Quality &amp; Metrics</h2>

      {metrics && (
        <dl className="mb-4 grid grid-cols-2 gap-x-4 gap-y-2 text-sm sm:grid-cols-3">
          <Stat label="Sources used" value={`${metrics.sources_used}/${metrics.sources_retrieved}`} />
          <Stat label="High-quality" value={String(metrics.high_quality_sources)} />
          <Stat label="Citation coverage" value={`${Math.round(metrics.citation_coverage * 100)}%`} />
          <Stat label="Contradictions" value={String(metrics.contradictions_flagged)} />
          <Stat label="Refinements" value={String(metrics.refine_count)} />
          {metrics.time_to_final_seconds !== null && (
            <Stat label="Time to final" value={`${Math.round(metrics.time_to_final_seconds)}s`} />
          )}
        </dl>
      )}

      {evaluation && (
        <div>
          <div className="mb-2 flex items-center gap-2">
            <span className="text-sm font-medium">Benchmarks (PRD §24):</span>
            <span
              className={`rounded-full border px-2 py-0.5 text-xs font-medium ${
                evaluation.passed
                  ? "border-green-300 bg-green-100 text-green-800"
                  : "border-amber-300 bg-amber-100 text-amber-800"
              }`}
            >
              {evaluation.passed ? "all passed" : "some failed"}
            </span>
          </div>
          <ul className="space-y-1 text-sm">
            {evaluation.benchmarks.map((b) => (
              <li key={b.name} className="flex items-start gap-2">
                <span aria-hidden>{b.passed ? "✅" : "⚠️"}</span>
                <span>
                  <span className="font-medium">{b.name.replace(/_/g, " ")}</span>
                  {" — "}
                  <span className="text-gray-600">{b.detail}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-xs text-gray-500">{label}</dt>
      <dd className="font-semibold">{value}</dd>
    </div>
  );
}
