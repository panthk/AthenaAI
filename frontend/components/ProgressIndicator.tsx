import { PIPELINE_STEPS, currentStep, isFailed, failureMessage } from "@/lib/status";

// Staged progress bar shown while a run is in flight (PRD §19 "staged progress").
export function ProgressIndicator({ status }: { status: string }) {
  if (isFailed(status)) {
    return (
      <div className="rounded-lg border border-rose-300 bg-rose-50 p-4 text-rose-800">
        {failureMessage(status)}
      </div>
    );
  }

  const active = currentStep(status);
  return (
    <div>
      <ol className="flex flex-wrap items-center gap-2">
        {PIPELINE_STEPS.map((step, i) => {
          const done = i < active;
          const isActive = i === active;
          return (
            <li key={step} className="flex items-center gap-2">
              <span
                className={`flex h-6 w-6 items-center justify-center rounded-full text-xs font-semibold ${
                  done
                    ? "bg-green-600 text-white"
                    : isActive
                      ? "bg-athena text-white"
                      : "bg-gray-200 text-gray-500"
                }`}
              >
                {done ? "✓" : i + 1}
              </span>
              <span className={isActive ? "font-medium" : "text-gray-500"}>
                {step}
                {isActive ? "…" : ""}
              </span>
              {i < PIPELINE_STEPS.length - 1 && (
                <span className="mx-1 text-gray-300">→</span>
              )}
            </li>
          );
        })}
      </ol>
    </div>
  );
}
