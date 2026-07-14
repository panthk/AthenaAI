"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { getSession, getProgress, ApiError } from "@/lib/api";
import type { ProgressEvent, SessionDetail } from "@/lib/types";
import { isTerminal } from "@/lib/status";
import { ProgressIndicator } from "@/components/ProgressIndicator";
import { ProgressFeed } from "@/components/ProgressFeed";
import { ReportView } from "@/components/ReportView";
import { SourcePanel } from "@/components/SourcePanel";
import { RefineForm } from "@/components/RefineForm";
import { ExportButtons } from "@/components/ExportButtons";
import { QualityPanel } from "@/components/QualityPanel";

const POLL_MS = 1500;

// Results page (PRD §14.2): polls the run to completion, shows a live activity
// feed + staged progress, then renders the report, sources, refine, and export.
export default function ResultsPage() {
  const params = useParams<{ id: string }>();
  const id = params.id;

  const [session, setSession] = useState<SessionDetail | null>(null);
  const [events, setEvents] = useState<ProgressEvent[]>([]);
  const [error, setError] = useState<string | null>(null);
  const statusRef = useRef<string>("pending");

  const poll = useCallback(async () => {
    try {
      const [data, progress] = await Promise.all([
        getSession(id),
        getProgress(id).catch(() => null),
      ]);
      statusRef.current = data.status;
      setSession(data);
      if (progress) setEvents(progress.events);
    } catch (err) {
      setError(
        err instanceof ApiError && err.status === 404
          ? "Research session not found."
          : "Could not reach the backend.",
      );
    }
  }, [id]);

  useEffect(() => {
    void poll();
    const timer = setInterval(() => {
      // Stop hitting the server once the run reaches a terminal state; a refine
      // moves it out of "completed", which resumes polling on the next tick.
      if (!isTerminal(statusRef.current)) void poll();
    }, POLL_MS);
    return () => clearInterval(timer);
  }, [poll]);

  // When a refine starts, optimistically leave the terminal state so polling
  // resumes immediately.
  const onRefineStarted = useCallback(() => {
    statusRef.current = "refining";
    setSession((s) => (s ? { ...s, status: "refining" } : s));
  }, []);

  if (error) {
    return (
      <div className="space-y-4">
        <p className="rounded border border-rose-300 bg-rose-50 p-3 text-rose-800">
          {error}
        </p>
        <Link href="/" className="text-athena hover:underline">
          ← Back to home
        </Link>
      </div>
    );
  }

  if (!session) {
    return <p className="text-gray-500">Loading…</p>;
  }

  const running = !isTerminal(session.status);
  const hasReport = session.report !== null;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3">
        <Link href="/" className="text-sm text-athena hover:underline">
          ← New research
        </Link>
        {hasReport && <ExportButtons sessionId={session.id} />}
      </div>

      <div>
        <p className="text-sm text-gray-500">Research question</p>
        <h1 className="text-xl font-semibold">{session.query}</h1>
      </div>

      {(running || session.status === "refining") && (
        <div className="space-y-4 rounded-lg border border-gray-200 bg-white p-4">
          <ProgressIndicator status={session.status} />
          <div className="border-t border-gray-100 pt-3">
            <p className="mb-2 text-sm font-medium text-gray-500">Activity</p>
            <ProgressFeed events={events} running />
          </div>
        </div>
      )}

      {session.status.startsWith("failed") && (
        <div className="space-y-3">
          <ProgressIndicator status={session.status} />
          {events.length > 0 && (
            <details className="rounded-lg border border-gray-200 bg-white p-4">
              <summary className="cursor-pointer text-sm font-medium text-gray-500">
                Activity log
              </summary>
              <div className="mt-2">
                <ProgressFeed events={events} running={false} />
              </div>
            </details>
          )}
        </div>
      )}

      {session.status === "completed" && events.length > 0 && (
        <details className="rounded-lg border border-gray-200 bg-white p-4">
          <summary className="cursor-pointer text-sm font-medium text-gray-500">
            Activity log
          </summary>
          <div className="mt-2">
            <ProgressFeed events={events} running={false} />
          </div>
        </details>
      )}

      {session.report && (
        <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
          <div className="rounded-lg border border-gray-200 bg-white p-6">
            <ReportView report={session.report} />
          </div>
          <aside className="space-y-6">
            <QualityPanel sessionId={session.id} />
            <SourcePanel sources={session.sources} />
          </aside>
        </div>
      )}

      {hasReport && session.status === "completed" && (
        <div className="rounded-lg border border-gray-200 bg-white p-4">
          <RefineForm sessionId={session.id} onRefineStarted={onRefineStarted} />
        </div>
      )}
    </div>
  );
}
