// Maps backend session statuses to UI-friendly progress info. The pipeline
// statuses are: pending, planning, researching, critiquing, reporting,
// completed, refining, failed, failed_no_sources, failed_report.

export const PIPELINE_STEPS = [
  "Planning",
  "Researching",
  "Critiquing",
  "Reporting",
] as const;

const STATUS_TO_STEP: Record<string, number> = {
  pending: 0,
  planning: 0,
  researching: 1,
  critiquing: 2,
  reporting: 3,
  refining: 3,
};

const TERMINAL = new Set([
  "completed",
  "failed",
  "failed_no_sources",
  "failed_report",
]);

const FAILED_MESSAGES: Record<string, string> = {
  failed_no_sources: "No usable sources were found for this question.",
  failed_report: "Could not produce a report with valid citations.",
  failed: "The research run failed unexpectedly.",
};

export function isTerminal(status: string): boolean {
  return TERMINAL.has(status);
}

export function isFailed(status: string): boolean {
  return status.startsWith("failed");
}

export function failureMessage(status: string): string {
  return FAILED_MESSAGES[status] ?? "The research run failed.";
}

/** Zero-based index of the current/last active pipeline step. */
export function currentStep(status: string): number {
  if (status === "completed") return PIPELINE_STEPS.length;
  return STATUS_TO_STEP[status] ?? 0;
}

export function statusLabel(status: string): string {
  if (status === "completed") return "Completed";
  if (status === "refining") return "Refining";
  if (isFailed(status)) return "Failed";
  const step = STATUS_TO_STEP[status];
  return step === undefined ? "Working" : `${PIPELINE_STEPS[step]}…`;
}
