import { exportUrl } from "@/lib/api";

// Export buttons are plain download links (the browser handles the file), so
// they work without any client-side fetch/parse.
export function ExportButtons({ sessionId }: { sessionId: string }) {
  return (
    <div className="flex gap-2">
      <a
        href={exportUrl(sessionId, "markdown")}
        className="rounded border border-gray-300 px-3 py-1.5 text-sm font-medium hover:bg-gray-100"
      >
        Export Markdown
      </a>
      <a
        href={exportUrl(sessionId, "pdf")}
        className="rounded border border-gray-300 px-3 py-1.5 text-sm font-medium hover:bg-gray-100"
      >
        Export PDF
      </a>
    </div>
  );
}
