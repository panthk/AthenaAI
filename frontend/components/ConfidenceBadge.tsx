import type { Confidence } from "@/lib/types";

const STYLES: Record<Confidence, string> = {
  High: "bg-green-100 text-green-800 border-green-300",
  Medium: "bg-amber-100 text-amber-800 border-amber-300",
  Low: "bg-rose-100 text-rose-800 border-rose-300",
};

export function ConfidenceBadge({ confidence }: { confidence: Confidence }) {
  return (
    <span
      className={`inline-block rounded-full border px-2 py-0.5 text-xs font-medium ${STYLES[confidence]}`}
    >
      {confidence} confidence
    </span>
  );
}
