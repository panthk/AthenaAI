"use client";

import { useState } from "react";
import { refineResearch, ApiError } from "@/lib/api";

// Lets the user send a follow-up instruction to revise the report (PRD §13.2).
// On success it tells the parent to resume polling (the run goes async again).
export function RefineForm({
  sessionId,
  onRefineStarted,
}: {
  sessionId: string;
  onRefineStarted: () => void;
}) {
  const [instruction, setInstruction] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!instruction.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await refineResearch(sessionId, instruction.trim());
      setInstruction("");
      onRefineStarted();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Refine failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-2">
      <label className="block text-sm font-medium">Refine this report</label>
      <div className="flex gap-2">
        <input
          value={instruction}
          onChange={(e) => setInstruction(e.target.value)}
          placeholder="e.g. focus only on security and keep it short"
          className="flex-1 rounded border border-gray-300 px-3 py-2 text-sm"
          disabled={busy}
        />
        <button
          type="submit"
          disabled={busy || !instruction.trim()}
          className="rounded bg-athena px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
        >
          {busy ? "Sending…" : "Refine"}
        </button>
      </div>
      {error && <p className="text-sm text-rose-700">{error}</p>}
    </form>
  );
}
