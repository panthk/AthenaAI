import Link from "next/link";
import type { SessionSummary } from "@/lib/types";
import { StatusBadge } from "./StatusBadge";

// Research history (PRD §14.4): title/topic, timestamp, status; click to revisit.
export function HistoryList({ sessions }: { sessions: SessionSummary[] }) {
  if (sessions.length === 0) {
    return (
      <p className="text-sm text-gray-500">
        No research yet — your past sessions will appear here.
      </p>
    );
  }
  return (
    <ul className="divide-y divide-gray-200 rounded-lg border border-gray-200 bg-white">
      {sessions.map((s) => (
        <li key={s.id}>
          <Link
            href={`/research/${s.id}`}
            className="flex items-center justify-between gap-3 p-3 hover:bg-gray-50"
          >
            <div className="min-w-0">
              <p className="truncate font-medium">{s.query}</p>
              <p className="text-xs text-gray-500">
                {new Date(s.created_at).toLocaleString()}
              </p>
            </div>
            <StatusBadge status={s.status} />
          </Link>
        </li>
      ))}
    </ul>
  );
}
