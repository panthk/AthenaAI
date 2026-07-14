"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { createResearch, listSessions, ApiError } from "@/lib/api";
import type { SessionSummary } from "@/lib/types";
import { DEFAULT_PROVIDER, type ProviderId } from "@/lib/providers";
import { PromptBox } from "@/components/PromptBox";
import { ProviderSelector } from "@/components/ProviderSelector";
import { ExamplePrompts } from "@/components/ExamplePrompts";
import { HistoryList } from "@/components/HistoryList";

// Main page (PRD §14.1): prompt box, model selector, example prompts, history.
export default function HomePage() {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [provider, setProvider] = useState<ProviderId>(DEFAULT_PROVIDER);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sessions, setSessions] = useState<SessionSummary[]>([]);

  useEffect(() => {
    listSessions()
      .then(setSessions)
      .catch(() => setSessions([]));
  }, []);

  async function submit(q: string) {
    setBusy(true);
    setError(null);
    try {
      const { id } = await createResearch(q, provider);
      router.push(`/research/${id}`);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? `Could not start research: ${err.message}`
          : "Could not reach the backend. Is it running?",
      );
      setBusy(false);
    }
  }

  return (
    <div className="space-y-10">
      <section className="space-y-4">
        <h1 className="text-2xl font-bold">What do you want to research?</h1>
        <PromptBox
          value={query}
          onChange={setQuery}
          onSubmit={submit}
          busy={busy}
        />
        <ProviderSelector value={provider} onChange={setProvider} disabled={busy} />
        {error && (
          <p className="rounded border border-rose-300 bg-rose-50 p-3 text-sm text-rose-800">
            {error}
          </p>
        )}
        <ExamplePrompts onPick={setQuery} />
      </section>

      <section className="space-y-3">
        <h2 className="text-lg font-semibold">Recent research</h2>
        <HistoryList sessions={sessions} />
      </section>
    </div>
  );
}
