"use client";

import { useEffect, useRef } from "react";
import type { ProgressEvent } from "@/lib/types";

// A live activity feed of what the pipeline is doing right now. Completed steps
// show a check; the most recent step pulses while the run is still going.
export function ProgressFeed({
  events,
  running,
}: {
  events: ProgressEvent[];
  running: boolean;
}) {
  const bottomRef = useRef<HTMLDivElement>(null);

  // Keep the newest event in view as the feed grows.
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [events.length]);

  if (events.length === 0) {
    return (
      <p className="text-sm text-gray-500">
        {running ? "Starting up…" : "No activity recorded."}
      </p>
    );
  }

  return (
    <ol className="max-h-64 space-y-1.5 overflow-y-auto pr-1 text-sm">
      {events.map((e, i) => {
        const isLast = i === events.length - 1;
        const active = running && isLast;
        const failed = e.phase === "failed";
        return (
          <li key={e.seq} className="flex items-start gap-2">
            <span className="mt-0.5" aria-hidden>
              {failed ? "⚠️" : active ? (
                <span className="inline-block h-3 w-3 animate-pulse rounded-full bg-athena" />
              ) : (
                <span className="text-green-600">✓</span>
              )}
            </span>
            <span className={active ? "font-medium" : failed ? "text-rose-700" : "text-gray-700"}>
              {e.message}
            </span>
          </li>
        );
      })}
      <div ref={bottomRef} />
    </ol>
  );
}
