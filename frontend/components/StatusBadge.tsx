import { isFailed } from "@/lib/status";

export function StatusBadge({ status }: { status: string }) {
  const failed = isFailed(status);
  const done = status === "completed";
  const cls = failed
    ? "bg-rose-100 text-rose-800 border-rose-300"
    : done
      ? "bg-green-100 text-green-800 border-green-300"
      : "bg-blue-100 text-blue-800 border-blue-300";
  return (
    <span
      className={`inline-block rounded-full border px-2 py-0.5 text-xs font-medium ${cls}`}
    >
      {status}
    </span>
  );
}
