import { PROVIDERS, type ProviderId } from "@/lib/providers";

// Lets the user pick which LLM runs their research. Unavailable providers
// (Anthropic) are rendered but disabled with a "coming soon" note.
export function ProviderSelector({
  value,
  onChange,
  disabled,
}: {
  value: ProviderId;
  onChange: (id: ProviderId) => void;
  disabled?: boolean;
}) {
  return (
    <fieldset className="space-y-2" disabled={disabled}>
      <legend className="text-sm font-medium text-gray-500">Model</legend>
      <div className="flex flex-wrap gap-2">
        {PROVIDERS.map((p) => {
          const selected = value === p.id;
          const base =
            "flex flex-col items-start rounded-lg border px-3 py-2 text-left transition";
          const cls = !p.available
            ? "cursor-not-allowed border-gray-200 bg-gray-50 text-gray-400"
            : selected
              ? "border-athena bg-athena/10 text-athena"
              : "border-gray-300 bg-white hover:border-athena";
          return (
            <button
              key={p.id}
              type="button"
              aria-pressed={selected}
              disabled={!p.available}
              onClick={() => p.available && onChange(p.id)}
              className={`${base} ${cls}`}
            >
              <span className="text-sm font-semibold">
                {p.label}
                {!p.available && (
                  <span className="ml-1 rounded bg-gray-200 px-1.5 py-0.5 text-[10px] font-medium uppercase text-gray-500">
                    coming soon
                  </span>
                )}
              </span>
              <span className="text-xs opacity-80">{p.blurb}</span>
            </button>
          );
        })}
      </div>
    </fieldset>
  );
}
