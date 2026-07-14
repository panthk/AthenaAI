// Typed REST client for the Athena backend. Every call to the backend goes
// through here so the base URL and error handling live in one place.

import type {
  CreatedResponse,
  Evaluation,
  ProgressFeedResponse,
  SessionDetail,
  SessionMetrics,
  SessionSummary,
} from "./types";
import type { ProviderId } from "./providers";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "content-type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = (await res.json()) as { detail?: string };
      if (body.detail) detail = body.detail;
    } catch {
      // non-JSON error body; keep the status text
    }
    throw new ApiError(detail, res.status);
  }
  return (await res.json()) as T;
}

export function createResearch(
  query: string,
  provider: ProviderId,
): Promise<CreatedResponse> {
  return request<CreatedResponse>("/research", {
    method: "POST",
    body: JSON.stringify({ query, provider }),
  });
}

export function listSessions(): Promise<SessionSummary[]> {
  return request<SessionSummary[]>("/research");
}

export function getSession(id: string): Promise<SessionDetail> {
  return request<SessionDetail>(`/research/${id}`);
}

export function getProgress(id: string): Promise<ProgressFeedResponse> {
  return request<ProgressFeedResponse>(`/research/${id}/progress`);
}

export function getMetrics(id: string): Promise<SessionMetrics> {
  return request<SessionMetrics>(`/research/${id}/metrics`);
}

export function getEvaluation(id: string): Promise<Evaluation> {
  return request<Evaluation>(`/research/${id}/evaluation`);
}

export function refineResearch(id: string, instruction: string): Promise<CreatedResponse> {
  return request<CreatedResponse>(`/research/${id}/refine`, {
    method: "POST",
    body: JSON.stringify({ instruction }),
  });
}

// Export is a file download, so it's a plain URL the browser navigates to
// rather than a fetch we parse.
export function exportUrl(id: string, format: "markdown" | "pdf"): string {
  return `${API_BASE}/research/${id}/export?format=${format}`;
}
