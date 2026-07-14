"use client";

import { useState } from "react";

// The main query input (PRD §14.1): a large prompt box + submit button.
export function PromptBox({
  onSubmit,
  busy,
  value,
  onChange,
}: {
  onSubmit: (query: string) => void;
  busy: boolean;
  value: string;
  onChange: (v: string) => void;
}) {
  const [touched, setTouched] = useState(false);

  function submit(e: React.FormEvent) {
    e.preventDefault();
    setTouched(true);
    if (value.trim()) onSubmit(value.trim());
  }

  return (
    <form onSubmit={submit} className="space-y-3">
      <textarea
        value={value}
        onChange={(e) => onChange(e.target.value)}
        rows={4}
        placeholder="Ask a research question, e.g. “Compare REST and GraphQL for building APIs”"
        className="w-full resize-y rounded-lg border border-gray-300 p-4 text-lg shadow-sm focus:border-athena focus:outline-none focus:ring-1 focus:ring-athena"
        disabled={busy}
      />
      {touched && !value.trim() && (
        <p className="text-sm text-rose-700">Please enter a question.</p>
      )}
      <button
        type="submit"
        disabled={busy}
        className="rounded-lg bg-athena px-6 py-3 text-lg font-medium text-white shadow hover:bg-athena/90 disabled:opacity-50"
      >
        {busy ? "Starting research…" : "Research"}
      </button>
    </form>
  );
}
